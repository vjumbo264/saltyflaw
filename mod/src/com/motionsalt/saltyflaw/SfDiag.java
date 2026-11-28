package com.motionsalt.saltyflaw;

import java.util.HashSet;

/** TEMPORARY diagnostics (F-004 recon): logs each text-drawing method once, with a short stack. Never throws. */
public final class SfDiag {
    private static final HashSet<String> SEEN = new HashSet<String>();
    private SfDiag() {}

    public static void enter(String name) {
        try {
            synchronized (SEEN) {
                if (SEEN.size() > 300 || !SEEN.add(name)) return;
            }
            StringBuilder sb = new StringBuilder("DIAG draws-text ").append(name).append(" thread=").append(Thread.currentThread().getName()).append(" stack:");
            StackTraceElement[] st = new Throwable().getStackTrace();
            for (int i = 1; i < st.length && i < 9; i++) sb.append(" < ").append(st[i].getClassName()).append('.').append(st[i].getMethodName());
            SfLog.i(sb.toString());
        } catch (Throwable t) { /* ignore */ }
    }
}
