# SaltyFlaw & KeyFlaw Architecture Notes

## Base APK Profile (private reference repo, tag `keyflaw-1.6.0`)
- **Package ID**: `com.ryn.keyflaw` -> rebranded in SaltyFlaw to `com.motionsalt.saltyflaw`
- **Version**: `1.6.0` (`versionCode 42`, build date `2026-11-16`)
- **SDK Targets**: `minSdkVersion 26` (Android 8.0), `targetSdkVersion 36`
- **ABIs**: `arm64-v8a`, `armeabi-v7a` (no `x86_64`)
- **UI Stack**: Jetpack Compose (R8-minified classes in root/default package in `classes.dex` / `classes2.dex`) hosted inside `com.ryn.keyflaw.MainActivity` (`KeyflowMainBase`), plus helper Views/PopupMenus in `com.ryn.keyflaw.*`.
- **Native Libraries**:
  - `libkeyflow_identity.so` — native identity helper (paired with `com.angkin.keyflow.nativeverify.NativeIdentity`)
  - `libLiteRt.so`, `libLiteRtClGlAccelerator.so`, `liblitert_jni.so`, `libmediapipe_tasks_jni.so` — depth/segmentation ML runtimes
  - `libandroidx.graphics.path.so`, `libdatastore_shared_counter.so`

## Subsystems Mapped for SaltyFlaw Features

### 1. App Entry, Versioning, Gatekeeper, and Integrity (`F-000`)
- `com.ryn.keyflaw.MainActivity.onCreate`: initializes orientation, `KeyflawGateManager.initializeAndGate`, `SuiteManager.initialize`, handles incoming `.kfpack`/effect intents via `SuiteManager.handleIncomingIntent`, and writes runtime version metadata to `Lpg0;->VcEHm` (versionName), `Lpg0;->SxeTCYIx` (versionCode), and `Lpg0;->dIMoPdwA` (buildDate).
- `com.ryn.keyflaw.firebase.KeyflawGateManager`: checks Firebase Remote Config (`killSwitch`, `maintenanceMode`, `minVersion`, `latestVersion`) and can show a full-screen blocking dialog if out of date. SaltyFlaw neutralizes `evaluateGate(...)` so modded builds never get blocked.
- `com.angkin.keyflow.nativeverify.NativeIdentity` & `com.ryn.keyflaw.firebase.DuplicateAppGate`: already stubbed in the reference APK (`DuplicateAppGate` returns `false`; `NativeIdentity` returns fixed SHA-256 and KEK strings used by local asset decryption). `com.pairip.licensecheck.LicenseClient` has zero active callers.
- `GH54Yq.Y8PY5O0Ig`: constructs the FileProvider authority `"<package>.fileprovider"` for sharing exports/packages; `F-000` updates this and `AndroidManifest.xml` provider authorities to `com.motionsalt.saltyflaw`.

### 2. Timeline, Markers & Color Picker (`F-002`)
- **Timeline UI**: Compose screen `klpKJ` renders timeline controls and invokes `com.ryn.keyflaw.playback.TimelineBookmarkHelper` (`attachClickable`, `updateBookmarkState`, toggle/jump handlers).
- **Color Pickers in Base App**:
  - Compose color picker target model `Yt96Qy` (`ColorPickerTarget(id, label, color, allowNone, hasAlpha)`) rendered via Compose color picker sheet (`jVVaiG0a8`, `WHNQv`, `fE2nxiy`).
  - View/Dialog helper `com.ryn.keyflaw.style.LayerStyleUiHelper.openColorPickerDialog(Context, String, int, ColorPickListener)`.

### 3. Preview Menu & GL Render Pipeline (`F-003`)
- **Grid Menu**: `com.ryn.keyflaw.playback.TimelineMenuButton` (`render`, `showMenu`, `run`) opens an `android.widget.PopupMenu` anchored to the grid-icon button beside the timeline.
- **GL Rendering**: Shader compilation, FBO management, texture uploads, and composition passes run through `IaFjz` (EGL/GL utility & pass executor) driven by preview/export controllers (`UMJ4ceq`, `ApILm2ygx`, `Elht28PW`, `F2VKyhCn`). Preview display blits to the on-screen surface while offline export renders to `MediaCodec` encoder surface.

### 4. Text Layers, Editor, & Animations (`F-004`, `F-005`)
- **Model & Serialization**: Text layer content `DuKQPd` (stores text string, font family `VcEHm`, size, letter spacing, line height, outline, shadow, alignment, animation settings) serialized to/from project JSON in `f7rngDW`.
- **Rendering & Layout**: `urZI7sID4` computes per-character/per-line layouts and renders glyphs to `Bitmap`/`Canvas`/GL textures for both preview and export.
- **Editor UI**: Compose text editor using `TextFieldValue` (`b213KhoV`).
- **Text Animations**: `CC5lZe9b4` defines animation modes (`"Keyflow Classic"` vs `"After Effects"`), `m70xm3EiE` defines preset styles including `"Flow"`, and `Hvd8X4` / `kA2mdJ` implement `TextAnimationSolver` per-character transforms.

### 5. Effects Engine: KFPACK / KFPLUG (`F-001`)
- **Package `com.ryn.keyflaw.effects.loader`**:
  - `SuiteManager`: discovers external packs, manages install state, handles `ACTION_VIEW` intents.
  - `SuiteImporter`: extracts `.kfpack` / `.kfplug` ZIP archives into internal storage.
  - `SuiteParser`: parses `suite.json` and each effect's `manifest.json` (`passes`, `parameters`, `colorGroups`), compiling into `InstalledSuite` / `SuiteEffect` / `SuitePass` / `SuiteParameter`.
  - `SuiteRegistrar`: registers installed effects into KeyFlaw's effect catalog and GLSL shader runner.

## Mod Layer Layout (`mod/src/com/motionsalt/saltyflaw/`)
All new Java classes live under `com.motionsalt.saltyflaw.*`, compiled with `javac --release 11` against `android.jar`, converted via `d8` (`--min-api 26`), disassembled via `baksmali`, and merged as a separate `smali_classesN` dex directory during `scripts/build_apk.py`. Hooks in original smali stay single-line `invoke-static` calls wherever possible to maximize resilience across KeyFlaw updates.
