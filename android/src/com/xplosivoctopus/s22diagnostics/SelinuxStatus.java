package com.xplosivoctopus.s22diagnostics;

import java.io.FileInputStream;

/** Optional, unprivileged SELinux state read. Never requests su or writes policy. */
public final class SelinuxStatus {
    private SelinuxStatus() { }
    static String parse(byte[] bytes) {
        if (bytes.length != 1) return "Unknown";
        return bytes[0] == '1' ? "Enforcing" : bytes[0] == '0' ? "Permissive" : "Unknown";
    }
    public static String read() {
        try (FileInputStream input = new FileInputStream("/sys/fs/selinux/enforce")) {
            int first = input.read();
            if (first == -1 || input.read() != -1) return "Unknown";
            return parse(new byte[]{(byte)first});
        } catch (Exception e) {
            return "Unknown";
        }
    }
}
