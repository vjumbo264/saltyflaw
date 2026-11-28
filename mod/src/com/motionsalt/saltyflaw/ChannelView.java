package com.motionsalt.saltyflaw;

import android.opengl.EGL14;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.opengl.GLES20;
import android.util.Log;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;

/**
 * F-003: preview-only channel view (Normal / Red / Green / Blue / Alpha).
 *
 * Hooks that call into this class (see patches/F-003):
 *  - the Grid & guides popup row opens {@link ChannelDropdown}, which calls {@link #setMode};
 *  - {@link #afterDraw}: in the PREVIEW render loop, right after the renderer drew the frame and
 *    right before eglSwapBuffers. It copies the window surface into a texture and draws it back as
 *    grayscale. Export uses a different thread and never calls this, so export output is untouched.
 *
 * Normal mode returns immediately: nothing is drawn, so the preview is pixel-identical to before.
 * Every GL state value this pass touches is saved and restored, and any failure just disables the
 * pass (the preview keeps working as before).
 */
public final class ChannelView {
    private static final String TAG = "SaltyFlaw";

    private static volatile int mode = ChannelViewMath.NORMAL;
    private static volatile Runnable redraw;
    private static volatile Thread previewThread;
    private static String lastNote = "";

    // GL objects belong to one EGL context; they are re-created when the context changes.
    private static EGLContext glOwner;
    private static int program;
    private static int locSel;
    private static int locTex;
    private static int tex;
    private static int texW;
    private static int texH;
    private static boolean failed;

    private static final FloatBuffer QUAD = buildQuad();

    private ChannelView() {}

    public static int getMode() { return mode; }

    public static void setMode(int m) {
        mode = ChannelViewMath.clampMode(m);
        requestRedraw(); // the preview only draws on demand: without this the new view waits for the next edit
    }

    /** Wakes the preview render thread (set by the generated ChannelRedraw hook). */
    public static void setRedraw(Runnable r) { redraw = r; }

    public static void requestRedraw() {
        try {
            Runnable r = redraw;
            if (r != null) r.run();
        } catch (Throwable t) {
            Log.w(TAG, "channel view redraw request failed: " + t);
        }
    }

    private static void note(String what) {
        if (!what.equals(lastNote)) {
            lastNote = what;
            Log.i(TAG, "channel view: " + what);
        }
    }

    /** The selection resets to Normal whenever the preview GL context is (re)created. */
    public static void reset() {
        mode = ChannelViewMath.NORMAL;
    }

    /**
     * Replaces the renderer's glClearColor(r,g,b,a) for clears that carry a real alpha (see patches/F-003):
     * in Alpha view on the preview thread the frame starts transparent so Alpha shows true transparency.
     */
    public static void clearColor(float r, float g, float b, float a) {
        float alpha = a;
        try {
            alpha = ChannelViewMath.clearAlpha(mode, Thread.currentThread() == previewThread, a);
        } catch (Throwable ignored) { }
        GLES20.glClearColor(r, g, b, alpha);
    }

    // ---------------------------------------------------------------- display pass

    /** Called on the preview GL thread after the frame was drawn, before the buffer swap. */
    public static void afterDraw() {
        previewThread = Thread.currentThread(); // lets clearColor() tell the preview from an export
        final int m = mode;
        if (m == ChannelViewMath.NORMAL || failed) return;
        try {
            drawPass(m);
        } catch (Throwable t) {
            failed = true;
            Log.w(TAG, "channel view pass disabled: " + t);
        }
    }

    private static void drawPass(int m) {
        EGLDisplay dpy = EGL14.eglGetCurrentDisplay();
        EGLSurface surf = EGL14.eglGetCurrentSurface(EGL14.EGL_DRAW);
        EGLContext ctx = EGL14.eglGetCurrentContext();
        if (dpy == null || surf == null || ctx == null
                || EGL14.EGL_NO_SURFACE.equals(surf) || EGL14.EGL_NO_CONTEXT.equals(ctx)) {
            note("skipped, no current EGL surface");
            return;
        }

        int[] wh = new int[2];
        EGL14.eglQuerySurface(dpy, surf, EGL14.EGL_WIDTH, wh, 0);
        EGL14.eglQuerySurface(dpy, surf, EGL14.EGL_HEIGHT, wh, 1);
        final int w = wh[0], h = wh[1];
        if (w <= 0 || h <= 0) return;

        int[] one = new int[1];
        GLES20.glGetIntegerv(GLES20.GL_FRAMEBUFFER_BINDING, one, 0);
        if (one[0] != 0) { // the frame did not end on the window surface: leave it alone
            note("skipped, framebuffer " + one[0] + " is bound");
            return;
        }
        note("drawing " + ChannelViewMath.label(m) + " " + w + "x" + h);

        if (glOwner == null || !glOwner.equals(ctx)) { // new context: old ids are gone with it
            glOwner = ctx;
            program = 0;
            tex = 0;
            texW = 0;
            texH = 0;
        }
        if (program == 0 && !buildProgram()) {
            failed = true;
            return;
        }

        // ---- save the GL state this pass touches
        int[] vp = new int[4];
        GLES20.glGetIntegerv(GLES20.GL_VIEWPORT, vp, 0);
        int[] prog = new int[1];
        GLES20.glGetIntegerv(GLES20.GL_CURRENT_PROGRAM, prog, 0);
        int[] arrayBuf = new int[1];
        GLES20.glGetIntegerv(GLES20.GL_ARRAY_BUFFER_BINDING, arrayBuf, 0);
        int[] activeTex = new int[1];
        GLES20.glGetIntegerv(GLES20.GL_ACTIVE_TEXTURE, activeTex, 0);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        int[] tex0 = new int[1];
        GLES20.glGetIntegerv(GLES20.GL_TEXTURE_BINDING_2D, tex0, 0);
        boolean blend = GLES20.glIsEnabled(GLES20.GL_BLEND);
        boolean scissor = GLES20.glIsEnabled(GLES20.GL_SCISSOR_TEST);
        boolean depth = GLES20.glIsEnabled(GLES20.GL_DEPTH_TEST);
        boolean cull = GLES20.glIsEnabled(GLES20.GL_CULL_FACE);
        boolean stencil = GLES20.glIsEnabled(GLES20.GL_STENCIL_TEST);
        int[] attr0 = new int[1];
        int[] attr1 = new int[1];
        GLES20.glGetVertexAttribiv(0, GLES20.GL_VERTEX_ATTRIB_ARRAY_ENABLED, attr0, 0);
        GLES20.glGetVertexAttribiv(1, GLES20.GL_VERTEX_ATTRIB_ARRAY_ENABLED, attr1, 0);
        boolean[] cm = new boolean[4];
        // The write mask is boolean state; GL converts it to 0/1 for glGetIntegerv.
        int[] cmInt = new int[4];
        GLES20.glGetIntegerv(GLES20.GL_COLOR_WRITEMASK, cmInt, 0);
        for (int i = 0; i < 4; i++) cm[i] = cmInt[i] != 0;

        // ---- copy the finished frame into the texture
        if (tex == 0) {
            int[] t = new int[1];
            GLES20.glGenTextures(1, t, 0);
            tex = t[0];
        }
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, tex);
        if (w != texW || h != texH) {
            GLES20.glTexImage2D(GLES20.GL_TEXTURE_2D, 0, GLES20.GL_RGBA, w, h, 0,
                    GLES20.GL_RGBA, GLES20.GL_UNSIGNED_BYTE, null);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MIN_FILTER, GLES20.GL_NEAREST);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MAG_FILTER, GLES20.GL_NEAREST);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_S, GLES20.GL_CLAMP_TO_EDGE);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_T, GLES20.GL_CLAMP_TO_EDGE);
            texW = w;
            texH = h;
        }
        GLES20.glCopyTexSubImage2D(GLES20.GL_TEXTURE_2D, 0, 0, 0, 0, 0, w, h);

        // ---- draw it back as grayscale
        GLES20.glDisable(GLES20.GL_BLEND);
        GLES20.glDisable(GLES20.GL_SCISSOR_TEST);
        GLES20.glDisable(GLES20.GL_DEPTH_TEST);
        GLES20.glDisable(GLES20.GL_CULL_FACE);
        GLES20.glDisable(GLES20.GL_STENCIL_TEST);
        GLES20.glColorMask(true, true, true, true);
        GLES20.glViewport(0, 0, w, h);
        GLES20.glUseProgram(program);
        float[] sel = ChannelViewMath.selector(m);
        GLES20.glUniform4f(locSel, sel[0], sel[1], sel[2], sel[3]);
        GLES20.glUniform1i(locTex, 0);
        GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER, 0);
        QUAD.position(0);
        GLES20.glEnableVertexAttribArray(0);
        GLES20.glVertexAttribPointer(0, 2, GLES20.GL_FLOAT, false, 16, QUAD);
        QUAD.position(2);
        GLES20.glEnableVertexAttribArray(1);
        GLES20.glVertexAttribPointer(1, 2, GLES20.GL_FLOAT, false, 16, QUAD);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4);

        // ---- restore
        if (attr0[0] == 0) GLES20.glDisableVertexAttribArray(0);
        if (attr1[0] == 0) GLES20.glDisableVertexAttribArray(1);
        GLES20.glColorMask(cm[0], cm[1], cm[2], cm[3]);
        setEnabled(GLES20.GL_BLEND, blend);
        setEnabled(GLES20.GL_SCISSOR_TEST, scissor);
        setEnabled(GLES20.GL_DEPTH_TEST, depth);
        setEnabled(GLES20.GL_CULL_FACE, cull);
        setEnabled(GLES20.GL_STENCIL_TEST, stencil);
        GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER, arrayBuf[0]);
        GLES20.glUseProgram(prog[0]);
        GLES20.glViewport(vp[0], vp[1], vp[2], vp[3]);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, tex0[0]);
        GLES20.glActiveTexture(activeTex[0]);

        // A stray GL error would trip the app's own error checks on the next frame.
        int guard = 0;
        int err;
        while ((err = GLES20.glGetError()) != GLES20.GL_NO_ERROR && guard++ < 8) {
            if (guard == 1) Log.w(TAG, "channel view pass left GL error 0x" + Integer.toHexString(err));
        }
    }

    private static void setEnabled(int cap, boolean on) {
        if (on) GLES20.glEnable(cap); else GLES20.glDisable(cap);
    }

    private static boolean buildProgram() {
        int vs = compile(GLES20.GL_VERTEX_SHADER, ChannelViewMath.VERTEX_SHADER);
        int fs = compile(GLES20.GL_FRAGMENT_SHADER, ChannelViewMath.FRAGMENT_SHADER);
        if (vs == 0 || fs == 0) return false;
        int p = GLES20.glCreateProgram();
        GLES20.glAttachShader(p, vs);
        GLES20.glAttachShader(p, fs);
        GLES20.glBindAttribLocation(p, 0, "aPos");
        GLES20.glBindAttribLocation(p, 1, "aUv");
        GLES20.glLinkProgram(p);
        int[] ok = new int[1];
        GLES20.glGetProgramiv(p, GLES20.GL_LINK_STATUS, ok, 0);
        GLES20.glDeleteShader(vs);
        GLES20.glDeleteShader(fs);
        if (ok[0] == 0) {
            Log.w(TAG, "channel view program link failed: " + GLES20.glGetProgramInfoLog(p));
            GLES20.glDeleteProgram(p);
            return false;
        }
        program = p;
        locSel = GLES20.glGetUniformLocation(p, "uSel");
        locTex = GLES20.glGetUniformLocation(p, "uTex");
        return true;
    }

    private static int compile(int type, String src) {
        int s = GLES20.glCreateShader(type);
        GLES20.glShaderSource(s, src);
        GLES20.glCompileShader(s);
        int[] ok = new int[1];
        GLES20.glGetShaderiv(s, GLES20.GL_COMPILE_STATUS, ok, 0);
        if (ok[0] == 0) {
            Log.w(TAG, "channel view shader compile failed: " + GLES20.glGetShaderInfoLog(s));
            GLES20.glDeleteShader(s);
            return 0;
        }
        return s;
    }

    private static FloatBuffer buildQuad() {
        // x, y, u, v per vertex; full-screen strip; (0,0) of the texture = bottom-left = framebuffer origin
        float[] v = {
                -1f, -1f, 0f, 0f,
                 1f, -1f, 1f, 0f,
                -1f,  1f, 0f, 1f,
                 1f,  1f, 1f, 1f,
        };
        FloatBuffer fb = ByteBuffer.allocateDirect(v.length * 4).order(ByteOrder.nativeOrder()).asFloatBuffer();
        fb.put(v);
        fb.position(0);
        return fb;
    }
}
