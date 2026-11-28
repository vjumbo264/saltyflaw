package com.motionsalt.saltyflaw;

import android.graphics.Paint;
import android.text.Spannable;
import android.text.SpannableString;
import android.text.style.ForegroundColorSpan;
import java.util.WeakHashMap;

/**
 * F-004 renderer hook. Called by patched smali right before the text renderer draws one glyph run
 * with the FILL paint. Recolours that paint for the glyph's span (or restores the layer colour when
 * the glyph has no span). Never throws.
 */
public final class TextSpanHook {
    private static final class Entry { int base, applied; }
    private static final WeakHashMap<Paint, Entry> SEEN = new WeakHashMap<Paint, Entry>();

    private static int logged, calls;

    private static int wrapLogged;
    private static int probeLogged;

    private TextSpanHook() {}

    /** Called at the entry of the app's StaticLayout factory: returns the text with ForegroundColorSpans for stored ranges. Never throws. */
    public static CharSequence wrap(CharSequence text) {
        try {
            if (text == null || SpanStore.isEmpty()) return text;
            TextSpans sp = SpanStore.get(text.toString());
            if (probeLogged < 12) { probeLogged++; SfLog.i("F004 wrap probe len=" + text.length() + " cls=" + text.getClass().getSimpleName() + " match=" + (sp != null && !sp.isEmpty()) + " text=" + text.toString().replace('\n', ' ')); }
            if (sp == null || sp.isEmpty()) return text;
            SpannableString out = new SpannableString(text);
            int len = out.length();
            for (TextSpans.Span s : sp.list()) {
                int a = Math.max(0, Math.min(len, s.start)), b = Math.max(0, Math.min(len, s.end));
                if (b <= a || s.color == null) continue;
                out.setSpan(new ForegroundColorSpan(s.color.intValue()), a, b, Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
            if (wrapLogged < 6) { wrapLogged++; SfLog.i("F004 layout wrap len=" + len + " spans=" + sp.list().size()); }
            return out;
        } catch (Throwable t) {
            return text;
        }
    }


    public static void apply(CharSequence text, int index, Paint paint) {
        try {
            if (calls < 2 || (!SpanStore.isEmpty() && calls < 8)) { calls++; SfLog.i("F004 render call idx=" + index + " empty=" + SpanStore.isEmpty() + " len=" + (text == null ? -1 : text.length())); }
            if (SpanStore.isEmpty() || paint == null || text == null) return;
            if (paint.getStyle() != Paint.Style.FILL) return;
            TextSpans.Span st = SpanStore.get(text.toString()).styleAt(index);
            if (st != null && logged < 6) { logged++; SfLog.i("F004 render idx=" + index + " span color=" + st.color); }
            synchronized (SEEN) {
                int cur = paint.getColor();
                Entry e = SEEN.get(paint);
                int base = (e != null && cur == e.applied) ? e.base : cur;
                int want = base;
                if (st != null && st.color != null) want = (base & 0xFF000000) | (st.color.intValue() & 0x00FFFFFF);
                if (e == null) { e = new Entry(); SEEN.put(paint, e); }
                e.base = base;
                e.applied = want;
                if (want != cur) paint.setColor(want);
            }
        } catch (Throwable t) {
            // never break text rendering
        }
    }
}
