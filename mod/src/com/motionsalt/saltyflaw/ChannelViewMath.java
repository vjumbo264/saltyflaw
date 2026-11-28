package com.motionsalt.saltyflaw;

/**
 * F-003: pure (Android-free) definition of the preview channel views, so the math can be tested
 * on the JVM. {@link ChannelView} runs the very same selection on the GPU; the shader in
 * {@link #FRAGMENT_SHADER} is {@code gray = dot(pixel, selector(mode))}, which is exactly what
 * {@link #apply} computes here.
 *
 * Alpha handling (decision, see docs/DECISIONS.md): the preview framebuffer holds PREMULTIPLIED
 * RGBA (KeyFlaw composites with src-over on premultiplied values). The R/G/B views show the
 * stored premultiplied channel, i.e. the channel as it looks over black. For opaque pixels that
 * is identical to the straight channel; for translucent pixels it is the straight channel times
 * alpha. The Alpha view shows alpha itself. Output is always opaque.
 */
public final class ChannelViewMath {
    public static final int NORMAL = 0;
    public static final int RED = 1;
    public static final int GREEN = 2;
    public static final int BLUE = 3;
    public static final int ALPHA = 4;
    public static final int COUNT = 5;

    public static final String[] LABELS = {"Normal", "Red", "Green", "Blue", "Alpha"};

    /** Display pass fragment shader; uSel picks the channel (dot product with the pixel). */
    public static final String FRAGMENT_SHADER =
            "precision mediump float;\n"
            + "uniform sampler2D uTex;\n"
            + "uniform vec4 uSel;\n"
            + "varying vec2 vUv;\n"
            + "void main() {\n"
            + "    vec4 c = texture2D(uTex, vUv);\n"
            + "    float g = dot(c, uSel);\n"
            + "    gl_FragColor = vec4(g, g, g, 1.0);\n"
            + "}\n";

    public static final String VERTEX_SHADER =
            "attribute vec2 aPos;\n"
            + "attribute vec2 aUv;\n"
            + "varying vec2 vUv;\n"
            + "void main() {\n"
            + "    gl_Position = vec4(aPos, 0.0, 1.0);\n"
            + "    vUv = aUv;\n"
            + "}\n";

    private ChannelViewMath() {}

    /**
     * Mode chosen by a popup switch row. Rows: 0 = header, 1..4 = Red, Green, Blue, Alpha.
     * Off (any row) -> Normal; header on -> {@code lastChannel} (Red if none); channel row on -> that channel.
     */
    public static int modeForRow(int row, boolean on, int lastChannel) {
        if (!on) return NORMAL;
        if (row <= 0) {
            int m = clampMode(lastChannel);
            return m == NORMAL ? RED : m;
        }
        return clampMode(row);
    }

    public static int clampMode(int mode) {
        return (mode < NORMAL || mode >= COUNT) ? NORMAL : mode;
    }

    public static String label(int mode) {
        return LABELS[clampMode(mode)];
    }

    /** Weights applied to (r, g, b, a). Normal has no selector (the display pass is skipped). */
    public static float[] selector(int mode) {
        switch (clampMode(mode)) {
            case RED:   return new float[]{1f, 0f, 0f, 0f};
            case GREEN: return new float[]{0f, 1f, 0f, 0f};
            case BLUE:  return new float[]{0f, 0f, 1f, 0f};
            case ALPHA: return new float[]{0f, 0f, 0f, 1f};
            default:    return null;
        }
    }

    /**
     * CPU reference of the display pass for one premultiplied RGBA pixel in [0,1].
     * NORMAL returns the input unchanged (pixel-identical to the old preview).
     */
    public static float[] apply(int mode, float r, float g, float b, float a) {
        float[] sel = selector(mode);
        if (sel == null) return new float[]{r, g, b, a};
        float v = r * sel[0] + g * sel[1] + b * sel[2] + a * sel[3];
        return new float[]{v, v, v, 1f};
    }

    /** Same as {@link #apply} on a packed premultiplied ARGB_8888 int; returns packed ARGB. */
    public static int applyArgb(int mode, int argb) {
        if (clampMode(mode) == NORMAL) return argb;
        float a = ((argb >>> 24) & 0xFF) / 255f;
        float r = ((argb >>> 16) & 0xFF) / 255f;
        float g = ((argb >>> 8) & 0xFF) / 255f;
        float b = (argb & 0xFF) / 255f;
        float[] o = apply(mode, r, g, b, a);
        int v = Math.round(o[0] * 255f);
        return 0xFF000000 | (v << 16) | (v << 8) | v;
    }
}
