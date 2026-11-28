# Architecture & Design Decisions

## Branding & Icon Sources
- `branding/source/icon-mono-source.jpg`: Originally attached as `1795848045832_8b32f5a1.jpg` (black-on-white ink crystal + arc mark). Used for Android 13+ monochrome themed icon layer.
- `branding/source/icon-color-source.jpg`: Originally attached as `1795848053530_06ff7ef5.jpg` (pale blue ice/salt crystal + arc on dark background). Used for adaptive icon foreground/background and legacy mipmap icons.
- `applicationId`: `com.motionsalt.saltyflaw` (separate from original KeyFlaw so both install side-by-side).
- Display name: Defined in one place (`SaltyFlaw`) so it can be renamed to `MotionFlaw` with a one-line edit.
