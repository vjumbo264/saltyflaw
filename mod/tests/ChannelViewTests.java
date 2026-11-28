package com.motionsalt.saltyflaw.tests;

import com.motionsalt.saltyflaw.ChannelViewMath;

public final class ChannelViewTests {
    private static void check(boolean c, String m) { if (!c) throw new AssertionError("F-003 test failed: " + m); }
    private static void near(float a, float b, String m) { check(Math.abs(a - b) < 1e-6f, m + " (" + a + " vs " + b + ")"); }

    public static void run() {
        // Normal is the identity: pixel-identical to the previous preview
        float[] n = ChannelViewMath.apply(ChannelViewMath.NORMAL, 0.25f, 0.5f, 0.75f, 0.9f);
        check(n[0] == 0.25f && n[1] == 0.5f && n[2] == 0.75f && n[3] == 0.9f, "normal passes the pixel through");
        check(ChannelViewMath.selector(ChannelViewMath.NORMAL) == null, "normal has no display pass");
        int px = 0x80402010;
        check(ChannelViewMath.applyArgb(ChannelViewMath.NORMAL, px) == px, "normal packed pixel unchanged");

        // opaque pixel (R=0.2, G=0.6, B=0.8, A=1): each view shows its channel as gray, opaque
        float[] r = ChannelViewMath.apply(ChannelViewMath.RED, 0.2f, 0.6f, 0.8f, 1f);
        float[] g = ChannelViewMath.apply(ChannelViewMath.GREEN, 0.2f, 0.6f, 0.8f, 1f);
        float[] b = ChannelViewMath.apply(ChannelViewMath.BLUE, 0.2f, 0.6f, 0.8f, 1f);
        float[] a = ChannelViewMath.apply(ChannelViewMath.ALPHA, 0.2f, 0.6f, 0.8f, 1f);
        near(r[0], 0.2f, "red view value"); near(g[0], 0.6f, "green view value");
        near(b[0], 0.8f, "blue view value"); near(a[0], 1f, "alpha view of opaque pixel");
        for (float[] o : new float[][]{r, g, b, a}) {
            check(o[0] == o[1] && o[1] == o[2], "output is gray (r=g=b)");
            check(o[3] == 1f, "output is opaque");
        }

        // premultiplied handling: 50% alpha red (straight 1,0,0 -> premultiplied 0.5,0,0,0.5)
        float[] pr = ChannelViewMath.apply(ChannelViewMath.RED, 0.5f, 0f, 0f, 0.5f);
        float[] pg = ChannelViewMath.apply(ChannelViewMath.GREEN, 0.5f, 0f, 0f, 0.5f);
        float[] pa = ChannelViewMath.apply(ChannelViewMath.ALPHA, 0.5f, 0f, 0f, 0.5f);
        near(pr[0], 0.5f, "red view of translucent red = premultiplied value (as over black)");
        near(pg[0], 0f, "green view of translucent red is black");
        near(pa[0], 0.5f, "alpha view shows alpha");

        // fully transparent pixel: black in color views, black in alpha view
        for (int mode = 1; mode <= 4; mode++) {
            float[] t = ChannelViewMath.apply(mode, 0f, 0f, 0f, 0f);
            check(t[0] == 0f && t[3] == 1f, "transparent pixel is black in mode " + mode);
        }

        // packed 8-bit path: premultiplied ARGB 0xFF336699 -> R=0x33, G=0x66, B=0x99
        check(ChannelViewMath.applyArgb(ChannelViewMath.RED, 0xFF336699) == 0xFF333333, "packed red");
        check(ChannelViewMath.applyArgb(ChannelViewMath.GREEN, 0xFF336699) == 0xFF666666, "packed green");
        check(ChannelViewMath.applyArgb(ChannelViewMath.BLUE, 0xFF336699) == 0xFF999999, "packed blue");
        check(ChannelViewMath.applyArgb(ChannelViewMath.ALPHA, 0x80336699) == 0xFF808080, "packed alpha 0x80");

        // selector weights each pick exactly one channel
        for (int mode = 1; mode <= 4; mode++) {
            float[] s = ChannelViewMath.selector(mode);
            check(s.length == 4 && s[0] + s[1] + s[2] + s[3] == 1f, "selector sums to 1 for mode " + mode);
        }
        check(ChannelViewMath.selector(ChannelViewMath.ALPHA)[3] == 1f, "alpha selector uses the alpha weight");

        // out-of-range modes fall back to Normal; labels are in menu order
        check(ChannelViewMath.clampMode(-1) == 0 && ChannelViewMath.clampMode(99) == 0, "bad mode -> normal");
        check("Normal".equals(ChannelViewMath.label(0)) && "Alpha".equals(ChannelViewMath.label(4)), "labels");
        check(ChannelViewMath.FRAGMENT_SHADER.contains("dot(c, uSel)"), "shader uses the tested selector math");

        // popup rows: header on restores the last channel (Red by default), a channel row selects it, off -> Normal
        check(ChannelViewMath.modeForRow(0, true, 0) == ChannelViewMath.RED, "header on defaults to red");
        check(ChannelViewMath.modeForRow(0, true, ChannelViewMath.BLUE) == ChannelViewMath.BLUE, "header on restores last channel");
        check(ChannelViewMath.modeForRow(4, true, 1) == ChannelViewMath.ALPHA, "alpha row selects alpha");
        check(ChannelViewMath.modeForRow(2, false, 2) == ChannelViewMath.NORMAL, "active row off -> normal");
        check(ChannelViewMath.modeForRow(0, false, 3) == ChannelViewMath.NORMAL, "header off -> normal");
        check(ChannelViewMath.modeForRow(9, true, 1) == ChannelViewMath.NORMAL, "bad row -> normal");
    }
}
