package com.motionsalt.saltyflaw.tests;

import com.motionsalt.saltyflaw.TextSpans;
import com.motionsalt.saltyflaw.TextSpans.Span;
import java.util.List;

public final class TextSpansTests {
    private static void check(boolean c, String m) { if (!c) throw new AssertionError("F-004 test failed: " + m); }
    private static Span color(int c) { return new Span(0, 0, null, c, null, null); }
    private static Span font(String f) { return new Span(0, 0, f, null, null, null); }
    private static final int YELLOW = 0xFFFFFF00;

    public static void run() {
        // The feature example: "Hello World", select only "World" (6..11), font + colour
        TextSpans t = TextSpans.EMPTY.apply(6, 11, font("Serif")).apply(6, 11, color(YELLOW));
        List<Span> l = t.list();
        check(l.size() == 1 && l.get(0).start == 6 && l.get(0).end == 11, "one merged span over World: " + l);
        check("Serif".equals(l.get(0).family) && l.get(0).color == YELLOW, "span carries font and colour");
        check(t.styleAt(0).family == null && t.styleAt(0).color == null, "Hello keeps layer font and colour");
        check(t.styleAt(7).color == YELLOW, "World coloured");
        check(TextSpans.EMPTY.isEmpty() && TextSpans.EMPTY.styleAt(3).color == null, "no spans = old behaviour");

        // split: restyle the middle of a span, then merge back by re-applying the same value
        TextSpans a = TextSpans.EMPTY.apply(0, 10, color(1));
        TextSpans s = a.apply(3, 6, color(2));
        check(s.list().size() == 3 && s.styleAt(4).color == 2 && s.styleAt(1).color == 1 && s.styleAt(8).color == 1, "split into 3");
        TextSpans m = s.apply(3, 6, color(1));
        check(m.list().size() == 1 && m.list().get(0).start == 0 && m.list().get(0).end == 10, "merge back to 1");
        // overlay keeps other fields
        TextSpans o = TextSpans.EMPTY.apply(0, 5, font("A")).apply(2, 8, color(7));
        check("A".equals(o.styleAt(3).family) && o.styleAt(3).color == 7, "overlay keeps font");
        check(o.styleAt(6).family == null && o.styleAt(6).color == 7, "new part only colour");
        check(a.apply(5, 5, color(9)) == a && a.apply(6, 2, color(9)) == a, "empty/inverted range no-op");

        // edits on "Hello World" with span [6,11)
        TextSpans w = TextSpans.EMPTY.apply(6, 11, color(YELLOW));
        TextSpans before = w.replace(0, 0, 3); // insert 3 chars at start
        check(before.list().get(0).start == 9 && before.list().get(0).end == 14, "edit-before shifts");
        TextSpans inside = w.replace(8, 0, 2); // type inside World
        check(inside.list().get(0).start == 6 && inside.list().get(0).end == 13, "edit-inside extends");
        TextSpans after = w.replace(11, 0, 4); // type right after World: unstyled
        check(after.list().get(0).start == 6 && after.list().get(0).end == 11, "edit-after leaves span");
        TextSpans atStart = w.replace(6, 0, 2);
        check(atStart.list().get(0).start == 8 && atStart.list().get(0).end == 13, "insert at span start is unstyled");
        TextSpans delIn = w.replace(7, 2, 0); // delete 2 inside
        check(delIn.list().get(0).start == 6 && delIn.list().get(0).end == 9, "delete inside shrinks");
        TextSpans delAll = w.replace(6, 5, 0);
        check(delAll.isEmpty(), "delete whole span removes it");
        TextSpans delOver = w.replace(4, 4, 0); // removes 4..8, overlapping the start
        check(delOver.list().get(0).start == 4 && delOver.list().get(0).end == 7, "delete overlapping start trims");
        TextSpans delTail = w.replace(9, 5, 0); // removes 9..14 overlapping end
        check(delTail.list().get(0).start == 6 && delTail.list().get(0).end == 9, "delete overlapping end trims");
        TextSpans rep = w.replace(7, 2, 5); // replace inside span
        check(rep.list().get(0).start == 6 && rep.list().get(0).end == 14, "replace inside stretches");
        TextSpans repAll = w.replace(6, 5, 3); // replace the whole span text: stays styled
        check(repAll.list().get(0).start == 6 && repAll.list().get(0).end == 9, "replace whole span stays styled");
        TextSpans two = TextSpans.EMPTY.apply(0, 2, color(1)).apply(5, 8, color(2));
        TextSpans delMid = two.replace(1, 5, 0); // removes 1..6: trims both
        check(delMid.list().size() == 2 && delMid.list().get(0).end == 1 && delMid.list().get(1).start == 1 && delMid.list().get(1).end == 3, "delete across two spans: " + delMid.list());

        // clear
        TextSpans cl = a.clear(2, 4);
        check(cl.list().size() == 2 && cl.styleAt(3).color == null, "clear punches a hole");

        // serialization round trip, including odd characters and all fields
        TextSpans full = TextSpans.EMPTY.apply(0, 3, new Span(0, 0, "My \"Font\"\\x", -256, 12.5f, 700)).apply(5, 9, color(0xFF00FF00));
        TextSpans back = TextSpans.fromJson(full.toJson());
        check(back.list().equals(full.list()), "round trip: " + full.toJson() + " vs " + back.list());
        check(TextSpans.EMPTY.toJson().isEmpty(), "empty serialises to nothing (old projects unchanged)");

        // old / bad data loads as no spans, never crashes
        check(TextSpans.fromJson(null).isEmpty() && TextSpans.fromJson("").isEmpty() && TextSpans.fromJson("[]").isEmpty(), "missing = empty");
        check(TextSpans.fromJson("not json").isEmpty() && TextSpans.fromJson("[{\"s\":").isEmpty(), "malformed = empty");
        TextSpans ov = TextSpans.fromJson("[{\"s\":0,\"e\":6,\"c\":1},{\"s\":4,\"e\":9,\"c\":2}]");
        check(ov.styleAt(5).color == 2 && ov.styleAt(2).color == 1, "overlapping input normalised");
        check(full.clampTo(6).list().get(1).end == 6 && full.clampTo(4).list().size() == 1, "clampTo trims after load");
    }
}
