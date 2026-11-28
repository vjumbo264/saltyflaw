# F-005: "Text Explosion" text animation

Adds a **Text Explosion** preset to the text-animation preset list (next to Fade Up, Typewriter, Pop In,
Wave, Jitter, ...), category OUT. Because it is a normal preset (same animator spec type as the others),
it uses the same master sliders and keyframing as every other animation.

Look: per character, position/rotation/scale/opacity animate away from the text (From values:
Pos Y -250, Scale 250, Rotation 180, Opacity 0) with a Wiggly selector (correlation 0) giving each
character its own random direction/amount, swept in by the usual range-selector timing.
Tunable in `apply.py` (`vals`, `wig_vals`).

Hook (1): in the preset-class static initialiser, the finished list goes through
`com.motionsalt.saltyflaw.ExplosionBuilder.extend(List)`. The builder class is generated smali; any
failure inside it falls back to the plain list / base spec (never a crash).

Obfuscated names are discovered at patch time from anchors (see ANCHORS.md).
UNVERIFIED on device: exact look (selector combination semantics) needs a phone check.
