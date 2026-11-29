package com.motionsalt.saltyflaw;

import java.util.HashMap;

/** TEMPORARY diagnostics (F-004 recon): logs each text-drawing method once, with a short stack. Never throws. */
public final class SfDiag {
    private static final HashMap<String,Integer> SEEN = new HashMap<String,Integer>();
    private SfDiag() {}

    public static void enter(String name) {
        try {
            synchronized (SEEN) {
                if (SEEN.size() > 300) return;
                if (SpanStore.isEmpty()) return; // only log draws that happen AFTER a span exists (the viewport redraw we care about)
                Integer c = SEEN.get(name); int n = c == null ? 0 : c;
                if (n >= 12) return;
                SEEN.put(name, n + 1);
            }
            StringBuilder sb = new StringBuilder("DIAG draws-text ").append(name).append(" thread=").append(Thread.currentThread().getName()).append(" stack:");
            StackTraceElement[] st = new Throwable().getStackTrace();
            for (int i = 1; i < st.length && i < 40; i++) sb.append(" < ").append(st[i].getClassName()).append('.').append(st[i].getMethodName());
            SfLog.i(sb.toString());
        } catch (Throwable t) { /* ignore */ }
    }

    /** Ungated probe: logs the first 6 hits per name with a short stack (no user text). */
    public static void hit(String name) {
        try {
            synchronized (SEEN) {
                Integer c = SEEN.get("H:" + name); int n = c == null ? 0 : c;
                if (n >= 6 || SEEN.size() > 300) return;
                SEEN.put("H:" + name, n + 1);
            }
            StringBuilder sb = new StringBuilder("DIAG hit ").append(name).append(" thread=").append(Thread.currentThread().getName()).append(" stack:");
            StackTraceElement[] st = new Throwable().getStackTrace();
            for (int i = 1; i < st.length && i < 14; i++) sb.append(" < ").append(st[i].getClassName()).append('.').append(st[i].getMethodName());
            SfLog.i(sb.toString());
        } catch (Throwable t) { /* ignore */ }
    }
}
