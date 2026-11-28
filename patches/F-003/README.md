# F-003: Preview channel view (Normal / Red / Green / Blue / Alpha)

**What it does**: the Compose popup opened by the grid-icon button ("Grid & guides") now has a **Channel view** switch row (before "Cells"). Switching it on opens a chooser dialog: Normal / Red / Green / Blue / Alpha (active one checked); switching off restores Normal.
Red/Green/Blue show that channel of the preview as a grayscale image; Alpha shows the alpha of
the composited frame as grayscale. Preview only: nothing in the project changes and export is
never affected. The choice resets to Normal whenever the preview GL context is created (project open).

**Own code**: `mod/src/com/motionsalt/saltyflaw/ChannelViewMath.java` (pure math + shader text,
JVM-tested) and `ChannelView.java` (menu items + the GL display pass).

**How it works**: after the renderer finished a frame and before `eglSwapBuffers`, `ChannelView.afterDraw()`
copies the window surface (RGBA8888, it has real alpha) into a texture with `glCopyTexSubImage2D` and draws it
back full-screen with `gray = dot(pixel, selector)`. In Normal mode it returns immediately without any GL call,
so Normal is pixel-identical to before. All GL state it touches (program, viewport, buffers, texture binding,
blend/scissor/depth/cull/stencil, color mask, vertex attrib enables) is saved and restored, GL errors are drained,
and any failure disables the pass for the rest of the session instead of crashing.

**Hooks (`apply.py`)**
1. Compose popup class (found via the strings "Pinch to zoom" and "Cells"): one extra switch-row call before the "Cells" row, plus generated smali `ChannelRowClick` (anchors F003_POPUP_*, F003_ROW_*, F003_UNIT). The old android PopupMenu hook was on a different menu and was removed.
2. Preview render loop class (the only class calling `Renderer.onDrawFrame(GL10)` + `EGL14.eglSwapBuffers`):
   `ChannelView.afterDraw()` right after `onDrawFrame`.
3. Same class: `ChannelView.reset()` right after `onSurfaceCreated(GL10, EGLConfig)`.

**Why export is safe**: the export thread (the class that logs "Encoder surface submission failed") does not call
`onDrawFrame` and is not patched; only the preview loop is.

**Alpha / premultiplied decision**: the framebuffer is premultiplied. R/G/B views show the premultiplied channel
(the channel as seen over black; equals the straight channel where alpha = 1). Alpha view = frame alpha, which
includes the project background color's alpha because the preview clears to that color first.

**Known limits (not verified on a device)**: the letterbox area outside the picture is also converted (it is part of
the same surface); the pass runs every frame while a channel view is on (one extra full-screen copy + draw).

**Tests**: `mod/tests/ChannelViewTests.java` (identity in Normal, per-channel gray for known pixels, premultiplied
translucent pixel, transparent pixel, packed 8-bit path, selector weights, shader uses the tested dot product).
