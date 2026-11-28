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
