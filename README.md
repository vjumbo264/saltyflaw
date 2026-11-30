> **METHOD: read docs/METHOD.md first. We REPLACE subsystem logic with our own code behind small hooks; we do not patch deep in the original.**

# SaltyFlaw

An independent, community mod of the **KeyFlaw** Android video editor, by MOTIONSALT. It is an approved mod
(its author is on the KeyFlaw developer's list of mod publishers). Based on KeyFlaw; credit to KeyFlaw's developer.

**This repository does not contain the original app.** It contains only SaltyFlaw's own code, scripted patches
and build workflows. To build it you must supply your own legitimately obtained KeyFlaw APK.

## Features added on top of KeyFlaw
Marker colours (long-press the marker button), a preview channel view (Normal/R/G/B/Alpha), per-selection text
styling, a Text Explosion parameter on the Flow text animation, and an MSPACK effects engine next to KFPACK.
(Work in progress: see `BUILD_STATE.json`.)

## Install
Download an APK from the Releases page (arm64-v8a for most phones). The app id is `com.motionsalt.saltyflaw`,
so it installs **next to** KeyFlaw and never replaces it.

## How it is built
GitHub Actions decompiles the original APK at build time, applies the scripted patches in `patches/`, compiles
our own code in `mod/`, and re-signs the result. Nothing from the original is committed here.
- `build.yml` builds on pushes to `main`. `rebase.yml` (manual) moves everything onto a new KeyFlaw APK
  (`new_apk_url`); see `docs/UPDATE_GUIDE.md`.
- Pull requests from forks build **without** signing keys and without the maintainer's reference APK.
- Add a feature as a patch set under `patches/<id>/` (hooks + README) and register its anchors in `patches/ANCHORS.md`.

Unofficial; not affiliated with KeyFlaw beyond the developer's mod programme. See `NOTICE.md` and `LICENSE`.
