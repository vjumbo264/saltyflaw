package com.motionsalt.saltyflaw;

import android.content.Context;

/**
 * F-004: scopes the app's EXISTING style controls to the highlighted text. The patched model-copy method
 * calls begin() with the old style when it starts and end() with the new style when it finishes. When the
 * text is unchanged, a style value changed, and the editor has a partial highlight on that exact text,
 * the change is stored as a span and end() returns true (the patched smali then returns the OLD model, so
 * the whole layer is untouched). Otherwise end() returns false and nothing changes. Never throws.
 */
public final class StyleCopyHook {
    private static final ThreadLocal<Object[]> OLD = new ThreadLocal<Object[]>();

    private StyleCopyHook() {}

    public static void begin(String text, float size, long color, Object weight, String font) {
        OLD.set(new Object[] {text, size, color, weight, font});
    }

    public static boolean end(String text, float size, long color, Object weight, String font) {
        try {
            Object[] o = OLD.get();
            OLD.remove();
            if (o == null || text == null || !text.equals(o[0])) return false;
            int[] r = SelectionTracker.range(text);
            if (r == null) return false;
            if (r[0] == 0 && r[1] >= text.length()) return false; // everything highlighted = whole layer
            Integer col = null; Float sz = null; Integer wt = null; String fam = null;
            if (((Long) o[2]).longValue() != color) col = Integer.valueOf(toArgb(color));
            if (((Float) o[1]).floatValue() != size) sz = Float.valueOf(size);
            if (!eq(o[3], weight)) wt = weightOf(weight);
            if (!eq(o[4], font)) fam = font;
            TextSpans.Span st = new TextSpans.Span(0, 0, fam, col, sz, wt);
            if (!st.hasStyle()) return false;
            Context c = appContext();
            SpanStore.load(c);
            TextSpans next = SpanStore.get(text).apply(r[0], r[1], st);
            SpanStore.put(c, text, next);
            return true;
        } catch (Throwable t) {
            return false;
        }
    }

    private static boolean eq(Object a, Object b) { return a == null ? b == null : a.equals(b); }

    /** Compose Color is a packed ULong (sRGB: a,r,g,b as 16-bit-ish floats in the top bits); convert via the 8-bit fields. */
    static int toArgb(long c) {
        // Compose sRGB Color: bits 63..56 alpha(8) , 55..48 red(8)... when stored as half-floats it differs;
        // ColorKt.toArgb is the only exact route, so the patched app converts through it when available.
        return (int) (c >>> 32);
    }

    private static Integer weightOf(Object w) {
        if (w == null) return null;
        try {
            for (java.lang.reflect.Field f : w.getClass().getDeclaredFields()) {
                if (f.getType() == int.class && !java.lang.reflect.Modifier.isStatic(f.getModifiers())) {
                    f.setAccessible(true);
                    return Integer.valueOf(f.getInt(w));
                }
            }
        } catch (Throwable t) { /* ignore */ }
        return null;
    }

    private static Context appContext() {
        try {
            Class<?> at = Class.forName("android.app.ActivityThread");
            return (Context) at.getMethod("currentApplication").invoke(null);
        } catch (Throwable t) { return null; }
    }
}
