package com.xplosivoctopus.s22diagnostics;

import java.util.Arrays;

/** Dependency-free host tests. Never invokes su or contacts a device. */
public final class IdentityCheckTest {
    private static int checks;
    static void expect(IdentityCheck.Status expected, IdentityCheck.Status actual) {
        checks++;
        if (expected != actual) throw new AssertionError(expected + " != " + actual);
    }
    public static void main(String[] args) throws Exception {
        if (args.length > 0) {
            switch (args[0]) {
                case "root": System.out.println("uid=0(root) gid=0(root) groups=0(root)"); return;
                case "user": System.out.println("uid=10234(u0_a234) gid=10234(u0_a234)"); return;
                case "denied": System.out.println("Permission denied"); System.exit(1); return;
                case "flood": for (int i=0; i<100000; i++) System.out.print("0123456789"); return;
                case "sleep": Thread.sleep(10000); return;
                default: throw new AssertionError("unknown fixture");
            }
        }
        expect(IdentityCheck.Status.ROOT, IdentityCheck.parse(0, "uid=0(root) gid=0(root) groups=0(root)"));
        expect(IdentityCheck.Status.NOT_ROOT, IdentityCheck.parse(0, "uid=10234(u0_a234) gid=10234(u0_a234)"));
        expect(IdentityCheck.Status.DENIED, IdentityCheck.parse(1, "su: Permission denied"));
        expect(IdentityCheck.Status.DENIED, IdentityCheck.parse(1, "su: access denied"));
        expect(IdentityCheck.Status.ERROR, IdentityCheck.parse(1, "uid=0(root)"));
        for (String bad : new String[]{"", "hello uid=0(root)", "uid=zero", "uid=-1", "uid=4294967296", "uid=00(root)", "uid=0(root)\nuid=123(user)", "uid=0(root) uid=1(user)", "uid=0oops", "uid=0(root)\u0000", "uid=0(root)\nwarning"})
            expect(IdentityCheck.Status.ERROR, IdentityCheck.parse(0, bad));
        expect(IdentityCheck.Status.ERROR, IdentityCheck.parse(0, new String(new char[4097]).replace('\0','x')));
        if (!"Enforcing".equals(SelinuxStatus.parse(new byte[]{'1'})) ||
            !"Permissive".equals(SelinuxStatus.parse(new byte[]{'0'})) ||
            !"Unknown".equals(SelinuxStatus.parse(new byte[]{'2'})) ||
            !"Unknown".equals(SelinuxStatus.parse(new byte[]{})) ||
            !"Unknown".equals(SelinuxStatus.parse(new byte[]{'1','1'})))
            throw new AssertionError("SELinux bounded state parsing");
        final int[] calls = {0};
        IdentityCheck check = new IdentityCheck((command, timeout, cap) -> {
            if (!Arrays.equals(command, new String[]{"/system/bin/su", "-c", "id"})) throw new AssertionError("command changed");
            if (timeout != 15000 || cap != 4096) throw new AssertionError("bounds changed");
            calls[0]++;
            return calls[0] == 2 ? IdentityCheck.Status.ROOT : IdentityCheck.Status.DENIED;
        });
        if (calls[0] != 0) throw new AssertionError("automatic check");
        expect(IdentityCheck.Status.DENIED, check.check());
        // Simulates the next explicit check after manual manager authorization.
        expect(IdentityCheck.Status.ROOT, check.check());
        // Simulates manual revocation, without cached success or grant/revoke code.
        expect(IdentityCheck.Status.DENIED, check.check());
        if (calls[0] != 3) throw new AssertionError("hidden retries");
        String java = System.getProperty("java.home") + System.getProperty("file.separator") + "bin" + System.getProperty("file.separator") + "java";
        IdentityCheck.ProcessRunner runner = new IdentityCheck.ProcessRunner();
        for (String fixture : new String[]{"root", "user", "denied", "flood", "sleep"}) {
            String[] command = {java, "-cp", System.getProperty("java.class.path"), IdentityCheckTest.class.getName(), fixture};
            long start = System.nanoTime();
            IdentityCheck.Status actual = runner.run(command, fixture.equals("sleep") ? 150 : 5000, 4096);
            expect(fixture.equals("root") ? IdentityCheck.Status.ROOT : fixture.equals("user") ? IdentityCheck.Status.NOT_ROOT : fixture.equals("denied") ? IdentityCheck.Status.DENIED : IdentityCheck.Status.ERROR, actual);
            if ((System.nanoTime()-start)/1000000 > 7000) throw new AssertionError("unbounded execution");
        }
        expect(IdentityCheck.Status.ERROR, runner.run(new String[]{"nonexistent-diagnostic-test-command"}, 100, 4096));
        System.out.println("PASS " + checks + " assertions; parser, repeat authorization sequence, real child timeout/output cap");
    }
}
