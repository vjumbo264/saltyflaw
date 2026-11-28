# SaltyFlaw Toolchain & Build Pipeline

## Pinned Tools
All CI builds (`build.yml` and `rebase.yml`) use identical pinned versions so builds are reproducible from a phone or clean runner:
- **JDK**: Eclipse Temurin Java 17 (`actions/setup-java@v4`, bytecode target `--release 11` for `mod/src`)
- **Python**: 3.12 (standard library only for patchers/build scripts; `Pillow` only needed when regenerating icon PNGs from `branding/source/`)
- **Apktool**: `v2.10.0` (`apktool_2.10.0.jar`, includes `smali`/`baksmali` 3.0.x)
- **Android SDK**: `platforms;android-35` (`android.jar`) + `build-tools;35.0.0` (`d8`, `aapt2`, `zipalign`, `apksigner`)

## Build Flow (`scripts/build_apk.py`)
1. Decompile reference KeyFlaw APK with `apktool d` into a clean working directory.
2. Execute `scripts/apply_patches.py` to run each feature patcher (`patches/F-000/apply.py`, etc.) and emit `REBASE_REPORT.md`.
3. Compile `mod/src/**/*.java` using `javac --release 11 -cp android.jar`.
4. Convert Java `.class` files to Dalvik bytecode via `d8 --min-api 26`.
5. Disassemble the mod `classes.dex` into the next free `smali_classesN/` directory using `baksmali`.
6. Assemble the universal APK via `apktool b`.
7. Split ABI variants (`arm64-v8a` and `armeabi-v7a`) by stripping non-matching `lib/<abi>/` entries while keeping ZIP entry flags/compression intact.
8. Align all APKs with `zipalign -p -f 4` and sign (v1+v2+v3) via `apksigner` using the repository's Actions secrets (`SIGNING_KEYSTORE_BASE64`, `SIGNING_STORE_PASSWORD`, `SIGNING_KEY_ALIAS`, `SIGNING_KEY_PASSWORD`).
9. Run `scripts/smoke_test_apk.py` on every output APK to verify signature consistency, `com.motionsalt.saltyflaw` package ID, version code/name, app label, adaptive/monochrome icons, ABI native libs, and presence of all compiled `mod/src` classes in DEX.

## Rebrandable Display Name
The app display name is defined in a single file: `branding/app_name.txt`.
Changing that one line (e.g. from `SaltyFlaw` to `MotionFlaw`) automatically updates `@string/app_name`, FileProvider external folder paths, effect scan directories, and the runtime `SaltyFlawBranding` label on the next build.

## Signing Secrets
The Android release keystore is stored solely in GitHub Actions Secrets:
- `SIGNING_KEYSTORE_BASE64`
- `SIGNING_STORE_PASSWORD`
- `SIGNING_KEY_ALIAS`
- `SIGNING_KEY_PASSWORD`

Never regenerate this keystore once set; keeping the same key guarantees seamless in-place updates on Victor's device across every release.
