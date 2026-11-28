# SaltyFlaw Patch Anchors Registry

Every patch script under `patches/<feature-id>/apply.py` uses **semantic pattern anchors** instead of brittle line numbers or obfuscated class names whenever possible. When rebasing onto a new KeyFlaw APK, `scripts/apply_patches.py` executes every patcher in queue order and emits `REBASE_REPORT.md` listing exact anchor IDs if anything fails.

## Queue Execution Order
1. `F-000` — Foundation, branding, icons, authority, version, gate bypass, suite scan dirs
2. `F-002` — Marker color selection via long-press *(pending)*
3. `F-003` — Preview channel view switcher (`Normal`/`R`/`G`/`B`/`A`) *(pending)*
4. `F-004` — Per-selection text styling spans *(pending)*
5. `F-005` — Flow animation Text Explosion parameter + seeded Random *(pending)*
6. `F-001` — MSPACK multi-layer & cross-time effects engine *(pending)*

---

## F-000 Anchors

| Anchor ID | Target | Pattern Used | How to Re-find on KeyFlaw Update |
| --- | --- | --- | --- |
| `F000_MANIFEST_PACKAGE` | `AndroidManifest.xml` | Exact attribute `package="com.ryn.keyflaw"` | Inspect `AndroidManifest.xml` root `<manifest>` tag. |
| `F000_MANIFEST_AUTHORITIES` | `AndroidManifest.xml` | `android:authorities="com.ryn.keyflaw.` & `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` | Search `AndroidManifest.xml` for `com.ryn.keyflaw`. |
| `F000_APKTOOL_YML` | `apktool.yml` | `versionCode:` and `versionName:` YAML keys | Top-level `versionInfo` block in `apktool.yml`. |
| `F000_APP_NAME_STRING` | `res/values/strings.xml` | `<string name="app_name">...</string>` | Search `strings.xml` for `app_name`. |
| `F000_FILEPROVIDER_AUTHORITY` | Any smali containing both literals | `const-string v0, "com.ryn.keyflaw"` AND `const-string v1, ".fileprovider"` | `grep -rn '".fileprovider"' smali*/` |
| `F000_VERSION_CONSTANTS` | `smali*/com/ryn/keyflaw/MainActivity.smali` | Version string -> `sput-object` -> hex build code -> `sput` -> `YYYY-MM-DD` string | Inspect `MainActivity.onCreate(Landroid/os/Bundle;)V` right after `SuiteManager.handleIncomingIntent`. |
| `F000_ABOUT_BANNER` | Any smali `(Landroid/content/Context;Z)Ljava/lang/String;` | Contains `" (build "`, `"Device: "`, and `const-string v1, "Keyflaw"` | `grep -rn '"Device: "' smali*/` |
| `F000_ABOUT_VERSION_ROW` | Any smali calling both methods | `c4yZs8Hyy()Ljava/lang/String;` followed within 400 chars by `s0Vm9dE(ILjava/lang/String;)Ljava/lang/String;` | `grep -rn ' (build ' smali*/` to find the `Lyia4sM` version formatter method, then find its About UI caller. |
| `F000_GATE_MANAGER` / `F000_GATE_EVALUATE_METHOD` | `com/ryn/keyflaw/firebase/KeyflawGateManager.smali` | Exact signature `.method public static evaluateGate(Landroid/app/Activity;Lcom/ryn/keyflaw/firebase/AppRemoteConfig;Ljava/lang/Runnable;)V` | Unobfuscated class in `com.ryn.keyflaw.firebase`. |
| `F000_SUITE_SCAN_DIRS` | `com/ryn/keyflaw/effects/loader/SuiteManager.smali` | `const-string v2, "/storage/emulated/0/Android/media/com.ryn.keyflaw"` + `ArrayList;->add` | `grep -rn 'Android/media/com.ryn.keyflaw' smali*/` |
