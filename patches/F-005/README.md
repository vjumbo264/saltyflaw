# F-005: "Text Explosion" text animation

Adds a **Text Explosion** preset to the text-animation preset list (next to Fade Up, Typewriter, Pop In,
Wave, Jitter, ...), category OUT. Because it is a normal preset (same animator spec type as the others),
it uses the same master sliders and keyframing as every other animation.

Look: per character, position/rotation/scale/opacity animate away from the text (From values:
Pos Y -250, Scale 250, Rotation 180, Opacity 0) with Range-selector Smoothness 100 and a random-order seed, swept by sweeping the selector END from 0 to 100
(same helper the built-in OUT presets such as Pop Out use, anchor F005_SELECTOR_END_SWEEP). Chars scatter up/right with
per-char staggered timing; direction is NOT truly radial (engine has only fixed FROM_POS_X/Y).
Tunable in `apply.py` (`vals`, `wig_vals`).

Hook (1): in the preset-class static initialiser, the finished list goes through
`com.motionsalt.saltyflaw.ExplosionBuilder.extend(List)`. The builder class is generated smali; any
failure inside it falls back to the plain list / base spec (never a crash).

Obfuscated names are discovered at patch time from anchors (see ANCHORS.md).
Verified on emulator (emu/f005-smooth, run 46235486543): glyph mid-burst enlarged, rotated, displaced and semi-transparent.
