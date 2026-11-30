# Architecture & Design Decisions

## Branding & Icon Sources
- `branding/source/icon-mono-source.jpg`: Originally attached as `1795848045832_8b32f5a1.jpg` (black-on-white ink crystal + arc mark). Used for Android 13+ monochrome themed icon layer.
- `branding/source/icon-color-source.jpg`: Originally attached as `1795848053530_06ff7ef5.jpg` (pale blue ice/salt crystal + arc on dark background). Used for adaptive icon foreground/background and legacy mipmap icons.
- `applicationId`: `com.motionsalt.saltyflaw` (separate from original KeyFlaw so both install side-by-side).
- Display name: Defined in one place (`SaltyFlaw`) so it can be renamed to `MotionFlaw` with a one-line edit.

## Icon Generation Parameters (`branding/tools/generate_icons.py`)
- Sampled background color from `icon-color-source.jpg` 30px border median: `#111112` (`RGB(17, 17, 18)`).
- Color foreground alpha extraction: `delta = max(R-17, G-17, B-18, 0)` with soft ramp `alpha=0` at `<=14`, `alpha=255` at `>=38` to preserve crystal glow and dust without background seam.
- Monochrome themed icon alpha extraction from `icon-mono-source.jpg`: luminance `>=175` transparent, `<=95` opaque `#000000`, linear anti-aliasing in between so inner diamond outline and speckles remain legible cut-outs.
- Adaptive foreground/monochrome scale: `0.68` on `108dp` canvas (`59.5%` mark span inside `61.1%` Android adaptive safe zone).
- Legacy mipmap square scale: `0.86` with `20%` rounded-rect mask; legacy round scale: `0.82` with circular anti-aliased mask.
- Export icon: `branding/export/saltyflaw-icon-512.png` at `512x512` with `0.90` scale on `#111112`.
## F-000 Architecture & Pipeline Decisions
- **Single-place App Name**: `branding/app_name.txt` drives `@string/app_name`, `file_paths.xml`, `SuiteManager` Documents paths, and runtime `SaltyFlawBranding`.
- **Versioning**: CI builds compute `versionCode = 10000 + run_number` and `versionName = 1.6.0-sf.<run_number>` so every release has a unique tag (`v1.0.<run_number>`) and upgrades cleanly in place over earlier SaltyFlaw installs.
- **Background Icon Resource Type**: KeyFlaw `public.xml` declares `ic_launcher_background` as `type="drawable"`, so `generate_icons.py` emits a `<shape>` drawable at `patches/F-000/res/drawable/ic_launcher_background.xml` rather than a `<color>` value.
- **Gate Bypass Scope**: Only `KeyflawGateManager.evaluateGate` is bypassed (marks `sHasPassedInitialGate = true` and runs callback) so startup initialization (`SuiteManager.initialize`, cache purge) still executes.

## F-003 decisions (channel view)
- Implemented as a final display-stage pass on the PREVIEW render loop only (copy window surface -> grayscale draw), not as an effect/adjustment layer and not inside the shared renderer, so export (separate thread, never patched) is unaffected by construction.
- Premultiplied alpha: the preview surface holds premultiplied RGBA. R/G/B views show the stored (premultiplied) channel = channel over black; Alpha view shows alpha (includes the project background color's alpha). Output is opaque gray.
- Selection resets to Normal when the preview GL context is created (project open); it is not persisted.
- Menu uses native checkable PopupMenu items (existing menu style), appended after the existing item.
- Preview EGL config is RGBA8888 (EGL_ALPHA_SIZE 8), so the alpha channel is real.

- F-002 diagnostics: MarkerColorUi.DEBUG_TOASTS=true in the first fixed release shows "SaltyFlaw: marker long-press" on detection; failures always toast class+message. Remove the debug toast (flag=false) after Victor confirms on phone.

- F-000B: the watched branch is `wip-dev` (not `wip`): a pre-existing branch `wip/f-002b-playhead-color` blocks creating `wip` (git ref directory conflict) and was not deleted. Results go to branch `wip-results` of the PRIVATE reference repo because screenshots show the original app's UI.

## 2026-11-30: Replace, don't patch (Victor)
Standard method for all features: own implementation behind minimal hooks, per subsystem, as needed. Details and rules in docs/METHOD.md. Reason: obfuscated code is hard to patch; our own code survives KeyFlaw updates with only the hooks to re-find.

## 2026-11-30: F-004 closed with two documented limits (Victor asked to finish F-004)
- Per-range size is relative within the layer box (no canvas growth). Reason: the box size comes from the original obfuscated layout code; changing it is the same work as F-006's wrap box, which will own the text bounds. Spans of colour, font, weight and size are fully supported.
- Spans are stored in a side table keyed by the layer text (SharedPreferences) instead of the .project file. Reason: the original text model is immutable and shared by dozens of classes; writing into the project format risks old/new project compatibility. Old projects are untouched. Revisit when Victor receives the source or when the project format is owned by our own subsystem (METHOD.md).
