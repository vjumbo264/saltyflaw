# F-000: Foundation, Baseline Build, and Branding

## Purpose
Establishes the update-proof SaltyFlaw patch pipeline, isolates package identity so SaltyFlaw installs alongside stock KeyFlaw, generates full adaptive/monochrome/legacy icon sets, preserves attribution, and disables remote update/gate lockouts caused by rebranding and offline/modded usage.

## What `apply.py` Changes
1. **`AndroidManifest.xml` (`F000_MANIFEST`, `F000_MANIFEST_AUTHORITIES`)**
   - Changes `package="com.ryn.keyflaw"` to `package="com.motionsalt.saltyflaw"`.
   - Removes any `android:sharedUserId`.
   - Rewrites provider `android:authorities="com.ryn.keyflaw.*"` and `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` to `com.motionsalt.saltyflaw.*` while keeping Java class names (`com.ryn.keyflaw.MainActivity`, etc.) intact.
2. **`apktool.yml` (`F000_APKTOOL_YML`)**
   - Sets SaltyFlaw `versionCode` and `versionName` for clean in-place upgrades.
3. **`res/values/strings.xml` & `res/xml/file_paths.xml` (`F000_STRINGS_XML`, `F000_APP_NAME_STRING`)**
   - Reads the single display name from `branding/app_name.txt` (currently `SaltyFlaw`) and writes `@string/app_name` and exported-package file path `Documents/<AppName>/`.
4. **Icons (`F000_RES_DIR`)**
   - Replaces stock KeyFlaw launcher icons (`.webp` mipmaps and XML vector foreground/background) with generated assets from `patches/F-000/res/` (adaptive `<foreground>` + `<background>` + `<monochrome>` for Android 13+ themed icons and legacy mipmaps).
   - Cleans the obsolete `$ic_launcher_background__0` public entry so `aapt2` links cleanly.
5. **FileProvider Authority in Smali (`F000_FILEPROVIDER_AUTHORITY`)**
   - Updates `GH54Yq.Y8PY5O0Ig` (pattern-matched by `"com.ryn.keyflaw"` + `".fileprovider"`) to pass `"com.motionsalt.saltyflaw"` and `Android/data/com.motionsalt.saltyflaw/`.
6. **Version Constants & About Attribution (`F000_VERSION_CONSTANTS`, `F000_ABOUT_BANNER`, `F000_ABOUT_VERSION_ROW`)**
   - Updates `MainActivity.onCreate` runtime version fields (`Lpg0;->VcEHm`, `Lpg0;->SxeTCYIx`) to SaltyFlaw's version name and build code.
   - Hooks the About diagnostic formatter (`gx0.uRBL19FxQ`) and Settings -> About Version row (`z2ifoD5`) through `com.motionsalt.saltyflaw.SaltyFlawBranding` so both display `SaltyFlaw (Based on KeyFlaw)`.
7. **Gate Manager Neutralization (`F000_GATE_MANAGER`, `F000_GATE_EVALUATE_METHOD`)**
   - Replaces `KeyflawGateManager.evaluateGate` with a pass-through that removes any blocking overlay, marks `sHasPassedInitialGate = true`, and runs the continuation callback, while keeping `SuiteManager.initialize` and `PreRenderCacheManager.purgeDiskCache` running normally.
8. **Effects Scan Paths (`F000_SUITE_MANAGER`, `F000_SUITE_SCAN_DIRS`)**
   - Adds `Documents/<AppName>/Effects`, `Documents/<AppName>`, and `Android/media/com.motionsalt.saltyflaw` alongside KeyFlaw's existing media scan directories.
