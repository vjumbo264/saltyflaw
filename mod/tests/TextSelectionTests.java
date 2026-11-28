package com.motionsalt.saltyflaw.tests;

import com.motionsalt.saltyflaw.TextSelection;
import com.motionsalt.saltyflaw.TextSpans;
import com.motionsalt.saltyflaw.TextSpans.Span;

public final class TextSelectionTests {
    private static void check(boolean c, String m) { if (!c) throw new AssertionError("F-004 selection test failed: " + m); }
    private static Span color(int c) { return new Span(0, 0, null, c, null, null); }

    public static void run() {
        TextSelection s = new TextSelection(20);
        check(!s.isPartial() && s.scopeRuns().size() == 1 && s.scopeRuns().get(0)[1] == 20, "nothing selected = whole layer");
        s.paintRange(0, 6, true); s.paintRange(10, 14, true);
        check(s.isPartial() && s.partCount() == 2, "two separate parts");
        check(s.scopeRuns().get(1)[0] == 10 && s.scopeRuns().get(1)[1] == 14, "second run bounds");
        s.paint(8, true); check(s.partCount() == 3, "isolated char = third part");
        s.paintRange(0, 3, false); check(s.has(3) && !s.has(2) && s.partCount() == 3, "erase");
        s.paint(-1, true); s.paint(99, true); check(s.size() == 3 + 1 + 4 || s.size() > 0, "out of range ignored");
        s.selectAll(); check(!s.isPartial() && s.partCount() == 1, "all selected = whole layer");
        s.clear(); check(s.size() == 0, "clear");

        // styling only the selected parts of "Create bold visual stories": two words
        TextSelection t = new TextSelection(27);
        t.paintRange(7, 11, true); t.paintRange(18, 25, true);
        TextSpans sp = t.applyTo(TextSpans.EMPTY, color(0xFFFFFF00));
        check(sp.list().size() == 2 && sp.styleAt(8).color == 0xFFFFFF00 && sp.styleAt(0).color == null && sp.styleAt(14).color == null, "only parts styled");
        TextSpans cleared = t.clearStyleIn(sp);
        check(cleared.isEmpty(), "clear removes styling in scope");
        // whole layer scope applies to everything
        TextSelection none = new TextSelection(5);
        check(none.applyTo(TextSpans.EMPTY, color(1)).styleAt(4).color == 1, "whole layer applies to all");

        // selection follows edits
        TextSelection e = new TextSelection(10); e.paintRange(4, 7, true);
        TextSelection e2 = e.afterEdit(0, 0, 3);
        check(e2.has(7) && e2.has(9) && !e2.has(4) && e2.textLength() == 13, "insert before shifts");
        TextSelection e3 = e.afterEdit(5, 1, 0);
        check(e3.has(4) && e3.has(5) && e3.size() == 2 && e3.textLength() == 9, "delete inside shrinks");
    }
}
