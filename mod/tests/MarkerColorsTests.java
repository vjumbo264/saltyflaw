package com.motionsalt.saltyflaw.tests;

import com.motionsalt.saltyflaw.MarkerColors;

public final class MarkerColorsTests {
    private static void check(boolean c, String m) { if (!c) throw new AssertionError("F-002 test failed: " + m); }

    public static void run() {
        final long DEF = 0xFF2196F300000000L; // stand-in for the original theme (blue) color
        final int RED = 0xFFFF0000, GREEN = 0xFF00FF00;
        MarkerColors.clear();
        MarkerColors.setStore(null);
        MarkerColors.setActiveColor(MarkerColors.NO_COLOR);

        // default blue: a new marker without a chosen color keeps the original color
        MarkerColors.onMarkerCreated(1000);
        check(MarkerColors.colorFor(1000, DEF) == DEF, "default stays original blue");
        check(MarkerColors.serialize() == null, "no colors -> old file format (null)");

        // setting a color; two consecutive new markers use it
        MarkerColors.setActiveColor(RED);
        MarkerColors.onMarkerCreated(2000);
        MarkerColors.onMarkerCreated(3000);
        check(MarkerColors.colorOf(2000) == RED && MarkerColors.colorOf(3000) == RED, "two markers use RED");
        check(MarkerColors.colorFor(2000, DEF) == MarkerColors.toComposeColor(RED), "compose color conversion");
        check(MarkerColors.toComposeColor(RED) == 0xFFFF000000000000L, "compose packing of red");
        check(MarkerColors.colorFor(1000, DEF) == DEF, "earlier marker unaffected");

        // changing color affects only later markers (mixed colors)
        MarkerColors.setActiveColor(GREEN);
        MarkerColors.onMarkerCreated(4000);
        check(MarkerColors.colorOf(4000) == GREEN && MarkerColors.colorOf(2000) == RED, "mixed colors");

        // save + reload a project with mixed-color markers
        String saved = MarkerColors.serialize();
        MarkerColors.clear();
        check(MarkerColors.colorOf(2000) == MarkerColors.NO_COLOR, "cleared");
        MarkerColors.deserialize(saved);
        check(MarkerColors.colorOf(2000) == RED && MarkerColors.colorOf(3000) == RED
                && MarkerColors.colorOf(4000) == GREEN && MarkerColors.colorOf(1000) == MarkerColors.NO_COLOR,
                "round trip keeps mixed colors");

        // old project with no marker colors: everything blue, no crash on null/empty/garbage
        MarkerColors.deserialize(null);
        check(MarkerColors.colorFor(2000, DEF) == DEF, "old project (null) stays blue");
        MarkerColors.deserialize("");
        check(MarkerColors.colorFor(2000, DEF) == DEF, "old project (empty) stays blue");
        MarkerColors.deserialize("garbage;12:x;:5;7:");
        check(MarkerColors.serialize() == null, "malformed text ignored");

        // choosing "default" again goes back to blue for new markers; persistence via Store
        final int[] saveBox = {-1};
        MarkerColors.setStore(new MarkerColors.Store() {
            public int load() { return 0xFF112233; }
            public void save(int argb) { saveBox[0] = argb; }
        });
        check(MarkerColors.getActiveColor() == 0xFF112233, "active color loaded from store (restart)");
        MarkerColors.setActiveColor(RED);
        check(saveBox[0] == RED, "active color saved to store");
        MarkerColors.setActiveColor(MarkerColors.NO_COLOR);
        MarkerColors.onMarkerCreated(9000);
        check(MarkerColors.colorFor(9000, DEF) == DEF, "reset to default blue");
        MarkerColors.setStore(null);
        MarkerColors.clear();
        System.out.println("F-002 MarkerColors tests passed.");
    }
}
