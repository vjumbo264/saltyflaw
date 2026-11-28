# F-003: Preview channel view (Normal / Red / Green / Blue / Alpha)

**What it does**: the Compose popup opened by the grid-icon button ("Grid & guides") gets ONE **Channel view** row before
its "Cells" row. The row has its own icon (three overlapping circles), no switch, and a value line showing the active view
("Normal  \u25be"). Tapping it opens a single dropdown list (Normal / Red / Green / Blue / Alpha, active entry checked)
placed at the tapped row; picking an entry applies it at once. Red/Green/Blue show that channel of the preview as a
grayscale image (like After Effects' channel view); Alpha shows the alpha of the composited frame. Preview only: nothing in the
project changes and export is never affected. The choice resets to Normal whenever the preview GL context is created (project open).

**Own code**: `ChannelViewMath.java` (pure math and shader text, JVM-tested), `ChannelView.java` (the GL display pass and the
redraw request), `ChannelDropdown.java` (the dropdown list, plain views) and `ChannelViewUi.java` (logic called by the popup row).

**How it works**: after the renderer finished a frame and before `eglSwapBuffers`, `ChannelView.afterDraw()`
copies the window surface (RGBA8888, it has real alpha) into a texture with `glCopyTexSubImage2D` and draws it
back full-screen with `gray = dot(pixel, selector)`. In Normal mode it returns immediately without any GL call,
so Normal is pixel-identical to before. All GL state it touches (program, viewport, buffers, texture binding,
blend/scissor/depth/cull/stencil, color mask, vertex attrib enables) is saved and restored, GL errors are drained,
and any failure disables the pass for the rest of the session instead of crashing.

**Hooks (`apply.py`)**
1. Compose popup class (found via the strings "Pinch to zoom" and "Cells"): one call to the generated smali
   `ChannelSection.render(composer)` before the "Cells" row. The row is drawn by `sfChannelRow`, a **copy of the popup's own
   switch-row composable made at build time from the fresh decompile** (appended to the class that defines it) with (a) the trailing
   Switch visual call removed and (b) the recomposition-scope registration removed (it would re-invoke the original row and
   bring the switch back). Whole-row tap (the original toggleable modifier) calls `ChannelRowClick`, which opens the dropdown;
   as a `Runnable` it refreshes the row's state after a pick. Generated smali (all in `com/motionsalt/saltyflaw/`): `ChannelSection`,
   `ChannelRowClick`, `ChannelIcons`. Anchors: F003_POPUP_*, F003_ROW_* (incl. F003_ROW_SWITCH, F003_ROW_SCOPE), F003_UNIT,
   F003_REMEMBER_STATE, F003_MUTABLESTATE, F003_STATE_IFACE, F003_ICON_FACTORY, F003_ICON_BUILDER, F003_ICON_PATH_HELPERS.
2. Preview render loop class (the only class calling `Renderer.onDrawFrame(GL10)` + `EGL14.eglSwapBuffers`):
   `ChannelView.afterDraw()` right after `onDrawFrame`.
3. Same class: `ChannelView.reset()` right after `onSurfaceCreated(GL10, EGLConfig)`.
4. Preview thread constructor: `ChannelRedraw.attach(this)` (generated smali). **The preview renders on demand** (the thread waits for a
   "render requested" flag), so a channel change must set that flag and `notifyAll`, exactly like the app's own requestRender; otherwise the
   new view only appears after the next edit. Anchor F003_REDRAW_FLAG (shape `synchronized(lock){flag=true; lock.notifyAll()}`), F003_LOOP_CTOR.

**Why export is safe**: the export thread (the class that logs "Encoder surface submission failed") does not call
`onDrawFrame` and is not patched; only the preview loop is.

**Alpha / premultiplied decision**: the framebuffer is premultiplied. R/G/B views show the premultiplied channel
(the channel as seen over black; equals the straight channel where alpha = 1). Alpha view = frame alpha, which
includes the project background color's alpha because the preview clears to that color first.

**Known limits (not verified on a device)**: the letterbox area outside the picture is also converted (it is part of
the same surface); the pass runs every frame while a channel view is on (one extra full-screen copy + draw).

**Tests**: `mod/tests/ChannelViewTests.java` (identity in Normal, per-channel gray for known pixels, premultiplied
translucent pixel, transparent pixel, packed 8-bit path, selector weights, shader uses the tested dot product).
