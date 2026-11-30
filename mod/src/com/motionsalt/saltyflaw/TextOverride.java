package com.motionsalt.saltyflaw;

import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Typeface;
import android.os.Build;
import android.text.Layout;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.StaticLayout;
import android.text.TextPaint;
import android.text.style.AbsoluteSizeSpan;
import android.text.style.ForegroundColorSpan;
import android.text.style.TypefaceSpan;

import java.lang.reflect.Method;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * F-004: our own text drawing for layers that have highlighted parts. Called at the start of the original
 * text-layer draw method; returns true when it drew the layer (the original code is then skipped).
 * Layers with no spans never get here (has() is false), so old projects render exactly as before.
 * Each span can override font family, colour, size and weight on top of the layer style.
 */
public final class TextOverride {
    private static int logged = 0;
    private static int hasLogged = 0;
    private static final Map<String, Typeface> FONTS = new HashMap<String, Typeface>();

    private TextOverride() {}

    /** TEMPORARY test switch (REMOVE before release): highlight the last 5 chars of any text (yellow, weight 900, size x1.5). */
    private static final boolean DEBUG_FORCE = false;

    private static TextSpans spansFor(String text) {
        TextSpans s = SpanStore.isEmpty() ? null : SpanStore.get(text);
        if ((s == null || s.isEmpty()) && DEBUG_FORCE && text != null && text.length() >= 5) {
            int a = text.length() - 5, b = text.length();
            return TextSpans.EMPTY.apply(a, b, new TextSpans.Span(a, b, null, Integer.valueOf(0xFFFFEB3B), null, Integer.valueOf(900)));
        }
        return s;
    }

    public static boolean has(String text) {
        try {
            if (text == null) return false;
            TextSpans s = spansFor(text);
            boolean r = s != null && !s.isEmpty();
            if (!SpanStore.isEmpty() && hasLogged < 10) { hasLogged++; SfLog.i("F004 has? [" + text.replace('\n','~') + "]" + text.length() + " -> " + r + " keys=" + SpanStore.keys()); }
            return r;
        } catch (Throwable t) { return false; }
    }

    private static Typeface font(String cls, String method, String family) {
        if (family == null) return null;
        synchronized (FONTS) {
            if (FONTS.containsKey(family)) return FONTS.get(family);
            Typeface tf = null;
            try {
                Method m = Class.forName(cls).getMethod(method, String.class);
                tf = (Typeface) m.invoke(null, family);
            } catch (Throwable t) { SfLog.i("F004 font lookup failed " + family + " " + t); }
            FONTS.put(family, tf);
            return tf;
        }
    }

    private static Typeface withWeight(Typeface base, int weight, boolean italic) {
        if (base == null) base = Typeface.DEFAULT;
        try {
            if (Build.VERSION.SDK_INT >= 28 && weight > 0) return Typeface.create(base, weight, italic);
        } catch (Throwable t) { /* fall through */ }
        int style = (weight >= 600 ? Typeface.BOLD : Typeface.NORMAL) | (italic ? Typeface.ITALIC : 0);
        return Typeface.create(base, style);
    }

    public static boolean draw(Canvas canvas, String text, float w, float h, float scale, float sizeFactor,
                               String fontName, int weight, Object italicObj, float letterSpacing, Object alignObj,
                               int color, String resolverCls, String resolverMethod) {
        try {
            if (canvas == null || text == null || w <= 0 || h <= 0) return false;
            TextSpans spans = spansFor(text);
            if (spans == null || spans.isEmpty()) return false;
            boolean italic = String.valueOf(italicObj).contains("ITALIC");
            float basePx = sizeFactor * scale;
            if (basePx <= 0) return false;
            Typeface baseTf = withWeight(font(resolverCls, resolverMethod, fontName), weight, italic);

            if (logged < 12) SfLog.i("F004 base colour=0x" + Integer.toHexString(color) + " spans=" + spans.toJson());
            SpannableStringBuilder sb = new SpannableStringBuilder(text);
            List<TextSpans.Span> list = spans.clampTo(text.length()).list();
            for (TextSpans.Span sp : list) {
                int a = Math.max(0, sp.start), b = Math.min(text.length(), sp.end);
                if (a >= b) continue;
                if (sp.color != null) sb.setSpan(new ForegroundColorSpan((color & 0xFF000000) | (sp.color.intValue() & 0x00FFFFFF)), a, b, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                if (sp.size != null && sp.size.floatValue() > 0) sb.setSpan(new AbsoluteSizeSpan(Math.round(sp.size.floatValue() * scale), false), a, b, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                if (sp.family != null || sp.weight != null) {
                    Typeface tf = sp.family != null ? font(resolverCls, resolverMethod, sp.family) : baseTf;
                    tf = withWeight(tf, sp.weight != null ? sp.weight.intValue() : weight, italic);
                    sb.setSpan(new TypefaceSpan(tf), a, b, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                }
            }
            TextPaint tp = new TextPaint(android.graphics.Paint.ANTI_ALIAS_FLAG);
            tp.setTypeface(baseTf);
            tp.setTextSize(basePx);
            tp.setColor(color);
            if (basePx > 0) tp.setLetterSpacing(letterSpacing / basePx);
            String al = String.valueOf(alignObj);
            // The original lays text on its natural line(s) and scales the result to fit the layer box, so lay out
            // with a very wide width (only explicit newlines break) and scale down when wider than the box.
            StaticLayout lay = StaticLayout.Builder.obtain(sb, 0, sb.length(), tp, 20000)
                    .setAlignment(Layout.Alignment.ALIGN_NORMAL).setIncludePad(false).build();
            float nat = 0;
            for (int i = 0; i < lay.getLineCount(); i++) nat = Math.max(nat, lay.getLineWidth(i));
            // Fit scale comes from the SAME text with per-range sizes removed, so growing one range makes only that
            // range bigger (the rest keeps the size the original would give it) instead of shrinking everything to
            // fit the old box. The box itself is not grown (known limitation, logged in FINDINGS).
            SpannableStringBuilder sb0 = new SpannableStringBuilder(sb);
            for (AbsoluteSizeSpan x : sb0.getSpans(0, sb0.length(), AbsoluteSizeSpan.class)) sb0.removeSpan(x);
            StaticLayout lay0 = StaticLayout.Builder.obtain(sb0, 0, sb0.length(), tp, 20000)
                    .setAlignment(Layout.Alignment.ALIGN_NORMAL).setIncludePad(false).build();
            float nat0 = 0;
            for (int i = 0; i < lay0.getLineCount(); i++) nat0 = Math.max(nat0, lay0.getLineWidth(i));
            float k = (nat0 > w && nat0 > 0) ? w / nat0 : 1f;
            float lh0 = lay0.getHeight() * k;
            if (lh0 > h && lh0 > 0) k = k * (h / lh0);
            float cw = nat * k, ch = lay.getHeight() * k;
            // Never clip: if enlarged ranges make the styled text bigger than the layer canvas, shrink the whole
            // thing uniformly until it fits (relative sizes between ranges are preserved).
            float fit = 1f;
            if (cw > w && cw > 0) fit = Math.min(fit, w / cw);
            if (ch > h && ch > 0) fit = Math.min(fit, h / ch);
            if (fit < 1f) { k *= fit; cw = nat * k; ch = lay.getHeight() * k; }
            float ox = al.contains("RIGHT") || al.contains("END") ? (w - cw) : (al.contains("LEFT") || al.contains("START") ? 0f : (w - cw) / 2f);
            canvas.save();
            canvas.translate(ox, (h - ch) / 2f);
            canvas.scale(k, k);
            lay.draw(canvas);
            canvas.restore();
            if (logged < 12) { logged++; SfLog.i("F004 override drew len=" + text.length() + " spans=" + list.size() + " w=" + w + " h=" + h + " px=" + basePx + " nat=" + nat + " k=" + k); }
            return true;
        } catch (Throwable t) {
            SfLog.i("F004 override failed " + t);
            return false;
        }
    }
}
