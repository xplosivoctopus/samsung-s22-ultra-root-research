package com.xplosivoctopus.s22diagnostics;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.util.Locale;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Only returns a summary; raw child output never reaches the UI or storage. */
public final class IdentityCheck {
    public enum Status { ROOT, NOT_ROOT, DENIED, ERROR }
    interface Runner { Status run(String[] command, long timeoutMillis, int cap); }
    private final Runner runner;
    public IdentityCheck() { this(new ProcessRunner()); }
    IdentityCheck(Runner runner) { this.runner = runner; }

    /** Called once per explicit button press; never retries or changes manager policy. */
    public Status check() {
        return runner.run(new String[]{"/system/bin/su", "-c", "id"}, 15000, 4096);
    }

    private static final Pattern ID = Pattern.compile(
        "uid=(0|[1-9][0-9]{0,9})(?:\\([A-Za-z0-9_.-]+\\))?(?:[ \\t]+(?:gid|groups|context)=[^\\r\\n\\x00-\\x1f]+)*");

    static Status parse(int exit, String output) {
        if (output == null || output.length() > 4096) return Status.ERROR;
        String value = output.trim();
        // trim() would otherwise conceal malformed control bytes.
        if (output.indexOf('\0') >= 0) return Status.ERROR;
        if (exit != 0) {
            String lower = value.toLowerCase(Locale.ROOT);
            return lower.contains("permission denied") || lower.contains("access denied")
                ? Status.DENIED : Status.ERROR;
        }
        Matcher match = ID.matcher(value);
        if (!match.matches() || value.indexOf("uid=", 1) >= 0) return Status.ERROR;
        try {
            long uid = Long.parseLong(match.group(1));
            if (uid > 4294967295L) return Status.ERROR;
            return uid == 0 ? Status.ROOT : Status.NOT_ROOT;
        } catch (NumberFormatException e) { return Status.ERROR; }
    }

    /** Bounded pipe draining runs concurrently so a full pipe cannot block waitFor. */
    static final class ProcessRunner implements Runner {
        @Override public Status run(String[] command, long timeoutMillis, int cap) {
            Process process = null;
            Thread reader = null;
            try {
                process = new ProcessBuilder(command).redirectErrorStream(true).start();
                final Process child = process;
                final Capture capture = new Capture(child.getInputStream(), cap, child);
                reader = new Thread(capture, "identity-output");
                reader.setDaemon(true);
                reader.start();
                long deadline = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(timeoutMillis);
                if (!child.waitFor(timeoutMillis, TimeUnit.MILLISECONDS)) return Status.ERROR;
                long remaining = deadline - System.nanoTime();
                if (remaining > 0) reader.join(Math.max(1, TimeUnit.NANOSECONDS.toMillis(remaining)));
                if (reader.isAlive() || capture.failed) return Status.ERROR;
                return parse(child.exitValue(), capture.output.toString("UTF-8"));
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return Status.ERROR;
            } catch (Exception e) {
                return Status.ERROR;
            } finally {
                if (process != null) {
                    process.destroyForcibly();
                    // The daemon reader owns the output pipe. Do not block the UI worker
                    // closing a pipe held by an uncooperative descendant after a timeout.
                    try { process.getOutputStream().close(); } catch (Exception ignored) { }
                }
            }
        }
    }

    private static final class Capture implements Runnable {
        final InputStream input;
        final int cap;
        final Process process;
        final ByteArrayOutputStream output = new ByteArrayOutputStream();
        volatile boolean failed;
        Capture(InputStream input, int cap, Process process) {
            this.input = input; this.cap = cap; this.process = process;
        }
        @Override public void run() {
            try (InputStream stream = input) {
                byte[] buffer = new byte[256];
                int length;
                while ((length = stream.read(buffer)) != -1) {
                    if (length > cap - output.size()) {
                        failed = true;
                        process.destroyForcibly();
                        return;
                    }
                    output.write(buffer, 0, length);
                }
            } catch (Exception e) { failed = true; }
        }
    }
}
