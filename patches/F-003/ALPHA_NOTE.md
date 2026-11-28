# F-003 Alpha view: why a clear-color hook exists

The preview clears the frame to the project background (alpha 1) before composing, so the frame alpha was 1
everywhere and Alpha view was solid white. `patch_clear_alpha` (apply.py) redirects the renderer's
`glClearColor(r,g,b,a)` calls that carry a distinct alpha register to `ChannelView.clearColor`, which uses alpha 0
only when mode == Alpha AND the calling thread is the preview thread (recorded in `afterDraw`). Export, and every
other mode, keep the original clear. Logic: `ChannelViewMath.clearAlpha` (JVM-tested).

Anchors: the single class implementing `GLSurfaceView$Renderer` that calls `glClearColor(FFFF)V`; calls whose alpha
register equals the red register are skipped (offscreen zero/one clears). Matched 6 sites on KeyFlaw 1.6.0
(4 in the per-frame composition, 2 in a time-based render method; see FINDINGS), fails loudly (F003_RENDERER_CLASS / F003_CLEAR_COLOR) otherwise.
