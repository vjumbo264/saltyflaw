# Text Explosion: reference behaviour (from Victor's own simulator)

Source: `docs/reference/text-explosion-studio.html` (Victor's web prototype; open in any browser).
Victor's wish: the explosion must be one of the **text animations** (the "Flow" list: Fade Up, Typewriter, Pop In, Wave...),
obey the same master text-animation sliders and keyframes, and also have its own controls.

## Model to reproduce (the "Text Animator (Explode Out)" mode, `renderAnimatorFrame`)
Per item (character, or word if basedOn=words), with seeded random values fixed at build time (mulberry32):
`randOrder, randDist, randAngle, randScale, randRot, wigglePhase`.

    orderNorm  = randomOrder ? randOrder : index/(n-1)
    stagger    = orderNorm * duration * 0.35
    activeDur  = max(0.1, duration * 0.65)
    raw        = clamp((t - (startTime + stagger)) / activeDur, 0, 1);  if reverse: raw = 1 - raw
    eased      = raw ^ (1 + easeLow/100 * 2.2)
    baseAngle  = atan2(item.y - centerY, item.x - centerX)      // radial from layer centre
    angle      = baseAngle + randAngle * (wiggly/100) * 1.4
    dist       = spread * randDist * eased
    wiggle     = sin(t*14+phase) * (wiggly/100) * 18 * eased  (x), cos(t*12+phase) ... (y)
    pos        = origin + (cos(angle), sin(angle)) * dist + wiggle
    scale      = 1 + ((scale/100) * (0.7 + 0.5*randScale) - 1) * eased
    rotation   = rotation(deg) * randRot * eased
    alpha      = eased > 0.78 ? 1 - (eased-0.78)/0.22 : 1       // fades out at the tail
Defaults: spread 420, scale 240%, rotation 145, wiggly 65, start 0.8s, duration 1.6s, easeLow 75, randomOrder on.
Presets in the file: Explode Out (420/240/145/65), Word Blast (340/320/-45/30, words), Implode (reverse).
(The file also has a CC-Pixel-Polly shard mode; NOT required for KeyFlaw. Ignore unless Victor asks.)

## Mapping onto KeyFlaw (see docs/FINDINGS.md 2026-11-28T12:40 and patches/F-005)
- KeyFlaw text animations are presets (animator specs: POSITION/ROTATION/SCALE/OPACITY with FROM_* values + selectors).
- The animator spec has only fixed FROM_POS_X/Y, so "radial from centre" is NOT directly expressible; current patch
  approximates it with a Wiggly selector (random per-char amounts). A faithful version needs a hook in the per-glyph
  transform code to add `(cos a, sin a) * dist` per glyph (find where WIGGLE_POS_X / FROM_POS_X are applied: enum zRCXmpJf users).
- Random must be deterministic (seed from layer, stored in project); the prototype seeds with a constant.
- Own controls to expose: Spread, Scale, Rotation, Wiggly, Ease, Random Order, Reverse; the master sliders/keyframes come from the preset system.
