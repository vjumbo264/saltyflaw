package com.motionsalt.saltyflaw.tests;

import com.motionsalt.saltyflaw.SelectionTracker;
import com.motionsalt.saltyflaw.SpanStore;
import com.motionsalt.saltyflaw.StyleCopyHook;
import com.motionsalt.saltyflaw.TextSpans;

/** F-004: existing style controls are scoped to the native highlight. */
final class StyleScopeTests {
    private static void check(boolean c, String m) { if (!c) throw new AssertionError("StyleScope: " + m); }
    private static long range(int s, int e) { return (((long) s) << 32) | (e & 0xFFFFFFFFL); }
    private static final long RED = 0xFFFF0000L << 32;
    private static final long YELLOW = 0xFFFFFF00L << 32;

    static void run() {
        String t = "Hello World";
        // partial highlight "World": a colour change becomes a span and the layer is untouched
        SelectionTracker.onValue(t, range(6, 11));
        StyleCopyHook.begin(t, 40f, RED, null, "Arial");
        check(StyleCopyHook.end(t, 40f, YELLOW, null, "Arial"), "partial highlight colour change diverted");
        TextSpans.Span s = SpanStore.get(t).styleAt(7);
        check(s.color != null && s.color.intValue() == 0xFFFFFF00, "span colour is yellow");
        check(SpanStore.get(t).styleAt(2).color == null, "Hello keeps the layer colour");
        // font change on the same highlight stacks on the span
        StyleCopyHook.begin(t, 40f, RED, null, "Arial");
        check(StyleCopyHook.end(t, 40f, RED, null, "Impact"), "font change diverted");
        check("Impact".equals(SpanStore.get(t).styleAt(8).family), "span font is Impact");
        check(SpanStore.get(t).styleAt(8).color != null, "earlier span colour kept");
        // nothing changed -> not diverted
        StyleCopyHook.begin(t, 40f, RED, null, "Arial");
        check(!StyleCopyHook.end(t, 40f, RED, null, "Arial"), "no style change is not diverted");
        // whole text highlighted = whole layer, normal behaviour
        SelectionTracker.onValue(t, range(0, 11));
        StyleCopyHook.begin(t, 40f, RED, null, "Arial");
        check(!StyleCopyHook.end(t, 40f, YELLOW, null, "Arial"), "full highlight applies to layer");
        // collapsed cursor = whole layer
        SelectionTracker.onValue(t, range(4, 4));
        check(SelectionTracker.range(t) != null, "collapsed cursor keeps the last highlight");
        SelectionTracker.clear(t);
        StyleCopyHook.begin(t, 40f, RED, null, "Arial");
        check(!StyleCopyHook.end(t, 40f, YELLOW, null, "Arial"), "no highlight applies to layer");
        // text edit (text differs) is never diverted
        SelectionTracker.onValue(t, range(6, 11));
        StyleCopyHook.begin(t, 40f, RED, null, "Arial");
        check(!StyleCopyHook.end("Hello", 40f, YELLOW, null, "Arial"), "text change not diverted");
        // size change on a highlight
        StyleCopyHook.begin(t, 40f, RED, null, "Arial");
        check(StyleCopyHook.end(t, 80f, RED, null, "Arial"), "size change diverted");
        check(SpanStore.get(t).styleAt(9).size != null && SpanStore.get(t).styleAt(9).size.floatValue() == 80f, "span size");
        // mixed sizes: layer 40, "Wor" 80 (from above) -> highlight "o" .. all of "World" scaled by the same factor
        String m = "Mixed Size";
        SelectionTracker.onValue(m, range(0, 5));
        StyleCopyHook.begin(m, 40f, RED, null, "Arial");
        check(StyleCopyHook.end(m, 80f, RED, null, "Arial"), "first part doubled");
        SelectionTracker.onValue(m, range(0, 10)); // whole text now highlighted, but sizes are mixed
        check(Float.isNaN(StyleCopyHook.displaySize(m, 0, 10, 40f)), "mixed sizes show no common value");
        check(StyleCopyHook.displaySize(m, 0, 5, 40f) == 80f, "uniform part shows its size");
        TextSpans scaled = StyleCopyHook.scaleSizes(SpanStore.get(m), 0, 10, 40f, 20f);
        check(scaled.styleAt(1).size.floatValue() == 40f, "80 scaled by 0.5 = 40");
        check(scaled.styleAt(7).size.floatValue() == 20f, "40 scaled by 0.5 = 20");
        // whole text highlighted + spans with sizes: layer changes, spans scale by the same factor
        String w = "Whole Text";
        SelectionTracker.onValue(w, range(0, 5));
        StyleCopyHook.begin(w, 40f, RED, null, "Arial");
        check(StyleCopyHook.end(w, 80f, RED, null, "Arial"), "part doubled");
        SelectionTracker.onValue(w, range(0, 10));
        StyleCopyHook.begin(w, 40f, RED, null, "Arial");
        check(!StyleCopyHook.end(w, 20f, RED, null, "Arial"), "full highlight size goes to layer");
        check(SpanStore.get(w).styleAt(1).size.floatValue() == 40f, "span size scaled with the layer");
        // end without begin never throws
        check(!StyleCopyHook.end(t, 1f, RED, null, "x"), "end without begin");
    }
}
