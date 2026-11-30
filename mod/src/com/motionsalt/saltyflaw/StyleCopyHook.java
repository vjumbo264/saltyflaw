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

    /** Flip the lowest mantissa bit (1 ULP): visually identical, never equal to the input, and flipping twice restores it. */
    public static float nudge(float v) {
        return Float.intBitsToFloat(Float.floatToRawIntBits(v) ^ 1);
    }

    public static void begin(String text, float size, long color, Object weight, String font) {
        OLD.set(new Object[] {text, size, color, weight, font});
    }

    public static boolean end(String text, float size, long color, Object weight, String font) {
        try {
            Object[] o = OLD.get();
            OLD.remove();
            if (o == null || text == null || !text.equals(o[0])) return false;
            int[] r = SelectionTracker.range(text);
            SfLog.i("F004 copy range=" + (r == null ? "none" : r[0] + "-" + r[1]) + " colorChanged=" + (((Long) o[2]).longValue() != color));
            if (r == null) return false;
            if (r[0] == 0 && r[1] >= text.length()) { // everything highlighted = whole layer (spans keep up relatively)
                float os = ((Float) o[1]).floatValue();
                if (os > 0f && size != os) {
                    TextSpans cur = SpanStore.get(text);
                    TextSpans sc = cur;
                    for (TextSpans.Span x : cur.list()) {
                        if (x.size != null) sc = sc.apply(x.start, x.end, new TextSpans.Span(0, 0, null, null, Float.valueOf(x.size.floatValue() * size / os), null));
                    }
                    if (sc != cur) SpanStore.put(appContext(), text, sc);
                }
                return false;
            }
            Integer col = null; Float sz = null; Integer wt = null; String fam = null;
            if (((Long) o[2]).longValue() != color) col = Integer.valueOf(toArgb(color));
            if (((Float) o[1]).floatValue() != size) sz = Float.valueOf(size);
            if (!eq(o[3], weight)) wt = weightOf(weight);
            if (!eq(o[4], font)) fam = font;
            TextSpans.Span st = new TextSpans.Span(0, 0, fam, col, null, wt);
            if (st.hasStyle() == false && sz == null) return false;
            Context c = appContext();
            SpanStore.load(c);
            TextSpans next = SpanStore.get(text);
            if (st.hasStyle()) next = next.apply(r[0], r[1], st);
            if (sz != null) next = scaleSizes(next, r[0], r[1], ((Float) o[1]).floatValue(), sz.floatValue());
            SpanStore.put(c, text, next);
            SfLog.i("F004 colour raw=0x" + Long.toHexString(color) + " old=0x" + Long.toHexString(((Long) o[2]).longValue()) + " argb=" + (col == null ? "null" : "0x" + Integer.toHexString(col.intValue())));
            SfLog.i("F004 span stored spans=" + next.list().size() + " empty=" + SpanStore.isEmpty());
            return true;
        } catch (Throwable t) {
            return false;
        }
    }

    /** Size control moved while mixed sizes are highlighted: every highlighted char is scaled by the same factor. */
    public static TextSpans scaleSizes(TextSpans spans, int start, int end, float layerSize, float newLayerSize) {
        if (layerSize <= 0f) return spans;
        float factor = newLayerSize / layerSize;
        int i = start;
        while (i < end) {
            float eff = effSize(spans, i, layerSize);
            int j = i + 1;
            while (j < end && effSize(spans, j, layerSize) == eff) j++;
            spans = spans.apply(i, j, new TextSpans.Span(0, 0, null, null, Float.valueOf(eff * factor), null));
            i = j;
        }
        return spans;
    }

    static float effSize(TextSpans spans, int i, float layerSize) {
        TextSpans.Span s = spans.styleAt(i);
        return s.size != null ? s.size.floatValue() : layerSize;
    }

    /** What the size control should show for [start,end): the common size, or NaN when sizes differ (mixed). */
    public static float displaySize(String text, int start, int end, float layerSize) {
        TextSpans sp = SpanStore.get(text);
        float first = effSize(sp, start, layerSize);
        for (int i = start + 1; i < end; i++) if (effSize(sp, i, layerSize) != first) return Float.NaN;
        return first;
    }

    private static boolean eq(Object a, Object b) { return a == null ? b == null : a.equals(b); }

    /** Compose Color is a packed ULong (sRGB: a,r,g,b as 16-bit-ish floats in the top bits); convert via the 8-bit fields. */
    static int toArgb(long c) {
        // Compose sRGB Color: bits 63..56 alpha(8) , 55..48 red(8)... when stored as half-floats it differs;
        // ColorKt.toArgb is the only exact route, so the patched app converts through it when available.
        // KeyFlaw 1.6.0 keeps text colours as a plain ARGB int in the LOW 32 bits (seen: 0xffffd60a); only fall back to the
        // Compose packing (ARGB in the high 32 bits) when the low half carries no colour.
        if ((c >>> 32) == 0L) return (int) c;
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
