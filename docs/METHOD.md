# THE METHOD: REPLACE, DON'T PATCH (decided by Victor, 2026-11-30)

**READ THIS FIRST. This is how every feature in SaltyFlaw is built.**

Do not spend your effort finding and patching deep inside the original app's obfuscated code.
Instead, for the subsystem a feature touches (text, markers, export, effects, ...):

1. **Find the narrow connection points** where the original app hands work to that subsystem
   (small hooks, anchored on strings/resource ids/signatures as in docs/UPDATE_GUIDE.md).
2. **Cut the original subsystem's logic out of the path** and put **our own implementation**
   behind those hooks, written in `mod/src/` (package `com.motionsalt.saltyflaw.*`).
   Learn what the original does by reading it (JADX, in the build only), then **re-implement it
   ourselves**. Never copy decompiled code into the public repo.
3. Our subsystem owns the behaviour and the data model. New features are added to OUR code,
   so a KeyFlaw update only forces us to re-find the few connection points, not to redo features.
4. Work **one subsystem at a time, only when a feature needs it**. Goal over time: our own
   replacement of the parts we care about, until we effectively have our own app core.

## Rules that stay in force
- Old projects (original KeyFlaw and earlier SaltyFlaw) must still open and look the same:
  read/write the original data format; anything new is optional (missing = old behaviour).
- Public repo = our own code only. Original APK, decompiled code, resources and any source
  from the developer stay in the private repo `vjumbo264/saltyflaw-reference` (PUBLIC REPOSITORY RULES).
- Connection points are still checked by `rebase.yml` and listed in `patches/ANCHORS.md`.
- Do not stop to report on problems you can fix. Stop only when truly blocked (see BUILD_PROMPT).

## First application: TEXT
`TextOverride` (own StaticLayout renderer behind the td5dR1AD hook) is the start of our text
subsystem. Next: it decides the layer bitmap/box size from the styled text itself (fixes F-004
clipping at large sizes), then owns wrap width (F-006) and explosion (F-005).
