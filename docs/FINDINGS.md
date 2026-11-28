# SaltyFlaw Lab Notebook (FINDINGS.md)

Append-only engineering notebook. Newest entries at the bottom. Never delete old entries; add corrections as new entries.

---

### 2026-11-28T08:21:18Z — Session Handoff Summary (F-000 Complete)
- Base APK: `keyflaw-original.apk` (`com.ryn.keyflaw`, v1.6.0 versionCode 42, sha256 `d02d8f686b75210ccdfd4dbfe321b146aaaff1933b357cfcbcd26c30b4b8b275`) archived at release tag `reference-keyflaw-original`.
- F-000 verified cleanly via GitHub Actions `build.yml` (release `v1.0.3`, universal + `arm64-v8a` + `armeabi-v7a`) and `rebase.yml` (`1.6.0-selftest` run `46125292203`).
- `scripts/build_apk.py` compiles `mod/src/**/*.java` with `javac --release 11`, converts via `d8 --min-api 26`, disassembles with apktool's bundled `baksmali` API (`DexToSmali.java`), and merges into `smali_classesN`.
- Key subsystems mapped in `docs/ARCHITECTURE.md` (need deep inspection before implementing each item):
  - F-002: `klpKJ`, `com.ryn.keyflaw.playback.TimelineBookmarkHelper`, `Yt96Qy`, `jVVaiG0a8`, `WHNQv`, `fE2nxiy`, `com.ryn.keyflaw.style.LayerStyleUiHelper`
  - F-003: `com.ryn.keyflaw.playback.TimelineMenuButton`, `IaFjz`, `UMJ4ceq`, `ApILm2ygx`, `Elht28PW`, `F2VKyhCn`
  - F-004: `DuKQPd`, `f7rngDW`, `urZI7sID4`, `b213KhoV`
  - F-005: `CC5lZe9b4`, `m70xm3EiE`, `Hvd8X4`, `kA2mdJ`
  - F-001: `com.ryn.keyflaw.effects.loader.{SuiteManager, SuiteImporter, SuiteParser, SuiteRegistrar}`

### 2026-11-28T08:48:00Z — Starting F-002 (Marker color selection via long-press)
- Intent: Decompile `keyflaw-original.apk` locally with `apktool_2.10.0.jar` and `jadx-1.5.1` to inspect `TimelineBookmarkHelper`, `klpKJ`, marker data model & project serialization, and the existing Compose/View color pickers (`Yt96Qy` / `LayerStyleUiHelper`).
