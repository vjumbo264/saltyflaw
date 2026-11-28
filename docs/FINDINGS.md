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

### 2026-11-28T09:30:00Z — F-002 recon (session 2, sandbox decompile worked)
- Sandbox CAN reach github.com + api.github.com; it CANNOT reach cf.linkulu.com (egress denied). Reference APK was fetched from release asset id 803583271 (sha256 matches). `java -jar apktool_2.10.0.jar d keyflaw.apk -o dec` works in sandbox (Java 21).
- Marker button: `com.ryn.keyflaw.playback.TimelineBookmarkHelper` (smali_classes2). It is a TOGGLE: `toggleCurrentBookmark()` calls static `sToggleBookmarkLambda` (type `pMq06i`) with `!sHasBookmark`. State is pushed from Compose screen `klpKJ` via `updateBookmarkState(ZLpMq06i;)V` (klpKJ.smali lines ~9177, ~11904). `attachClickable(PmaJrp)` wraps the button modifier via `ACLjbSF1.URJ8dKDdJ(...)` (clickable); called at klpKJ ~10070 and ~12079. Long-press hook point = replace/extend that clickable with combinedClickable (onLongClick).
- Marker model: class `wTEky` (Kotlin data class): `fzZ6OQ2f:J` = time, `v1mQyGQ4:String` = label. NO color field exists. 19 smali files reference it. Project list lives in `iTw0afA8.K1GLKUE` (List<wTEky>).
- Serialization in `f7rngDW`: save at ~5408 writes key "markers" as array; marker with empty label -> bare number (time), else object {"t": time, <key>: label}. Load at ~15603 accepts object or Number. => old projects tolerate extra keys.
- UNCONFIRMED design: do NOT change wTEky (too many users). Keep colors in a mod-side map `MarkerColors` (time->ARGB), persisted in project JSON under new key "markerColors" via hooks in f7rngDW save/load. Still to find: where timeline draws markers (blue constant) and where marker is added (the lambda body).

### 2026-11-28T09:50:00Z — F-002 recon part 2
- `kg7wSEfxx` "marker" strings are the Rhino JS scripting API, NOT the timeline: ignore for F-002.
- `fL1m1Lm` (Compose draw lambda, `invoke(Object)`) reads a `wTEky` from a state holder (`SxeTCYIx:Lyg4GTD`) and picks its color from theme constants: `LhwI6Aon;->zKR3n9rp:J` when a marker is present at the position, else `LhwI6Aon;->td5dR1AD:J`; `hwI6Aon->SxeTCYIx:J` also read. Candidate for the "blue marker" color (UNCONFIRMED: check hwI6Aon values; ruler marker flags may be drawn elsewhere too, grep other `LhwI6Aon;->zKR3n9rp` users).
- Next: (1) read `hwI6Aon` constants to confirm blue, (2) find the lambda behind `sToggleBookmarkLambda` (created in klpKJ near line 9177/11904) to see where `wTEky` is added to `iTw0afA8.K1GLKUE`, (3) find existing color picker entry (`LayerStyleUiHelper.openColorPickerDialog(Context,String,int,ColorPickListener)`) for reuse on long-press, (4) write `mod/src/.../MarkerColors.java` + `patches/F-002/apply.py`.
