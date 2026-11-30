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
            StringBuilder sb = new StringBuilder("DIAG draws-text ").append(name).append(extra == null ? "" : " text=[" + extra + "]").append(" thread=").append(Thread.currentThread().getName()).append(" stack:");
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
                if (n >= (name.startsWith("DK:") ? 3 : 6) || SEEN.size() > 3000) return;
                SEEN.put("H:" + name, n + 1);
            }
            StringBuilder sb = new StringBuilder("DIAG hit ").append(name).append(" thread=").append(Thread.currentThread().getName()).append(" stack:");
            StackTraceElement[] st = new Throwable().getStackTrace();
            for (int i = 1; i < st.length && i < (name.startsWith("DK:") ? 6 : 14); i++) sb.append(" < ").append(st[i].getClassName()).append('.').append(st[i].getMethodName());
            SfLog.i(sb.toString());
        } catch (Throwable t) { /* ignore */ }
    }

    // ---- framework-call probes (F-004 recon): call sites of Canvas/GLUtils are rewritten to these wrappers ----
    private static void fw(String kind) { fw(kind, null); }
    private static void fw(String kind, String extra) {
        try {
            StackTraceElement[] st = new Throwable().getStackTrace();
            if (st.length < 3) return;
            String key = "F:" + kind + ":" + st[2].getClassName() + "." + st[2].getMethodName() + (extra == null ? "" : ":" + extra);
            synchronized (SEEN) {
                Integer c = SEEN.get(key); int n = c == null ? 0 : c;
                if (n >= 3 || SEEN.size() > 400) return;
                SEEN.put(key, n + 1);
            }
            StringBuilder sb = new StringBuilder("DIAG fw ").append(kind).append(" thread=").append(Thread.currentThread().getName()).append(" stack:");
            for (int i = 2; i < st.length && i < 12; i++) sb.append(" < ").append(st[i].getClassName()).append('.').append(st[i].getMethodName());
            SfLog.i(sb.toString());
        } catch (Throwable t) { /* ignore */ }
    }
    public static void drawPath(android.graphics.Canvas c, android.graphics.Path p, android.graphics.Paint pt) { fw("drawPath"); c.drawPath(p, pt); }
    public static void drawBitmapXY(android.graphics.Canvas c, android.graphics.Bitmap b, float x, float y, android.graphics.Paint pt) { fw("drawBitmapXY"); c.drawBitmap(b, x, y, pt); }
    public static void drawBitmapRR(android.graphics.Canvas c, android.graphics.Bitmap b, android.graphics.Rect a, android.graphics.Rect d, android.graphics.Paint pt) { fw("drawBitmapRR"); c.drawBitmap(b, a, d, pt); }
    public static void drawText(android.graphics.Canvas c, String t, float x, float y, android.graphics.Paint pt) { fw("drawText", t == null ? null : (t.length() > 40 ? t.substring(0, 40) : t)); c.drawText(t, x, y, pt); }
    public static void texImage2D4(int a, int b, android.graphics.Bitmap bm, int d) { fw("texImage2D"); android.opengl.GLUtils.texImage2D(a, b, bm, d); }
    public static void texImage2D5(int a, int b, int c, android.graphics.Bitmap bm, int d) { fw("texImage2D5"); android.opengl.GLUtils.texImage2D(a, b, c, bm, d); }
}
