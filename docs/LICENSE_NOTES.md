# License & Integrity Notes

## Base APK Inspection (`keyflaw-original.apk`, v1.6.0 build 42)
- **Original Signer SHA-256 (`META-INF/KEYFLAW.RSA`)**: `286a5737b85a46d1d8f39f17d9e64f510b977c8f312f9ef3729a65827d74c0c2`
- **Bundled Third-Party Licenses inside APK**:
  - `assets/depth/LICENSE.txt` — **Apache License 2.0** (Depth Anything V2 model / runtime notice)
  - `assets/depth/LICENSE-MIT-MiDaS.txt` — **MIT License** (Intel ISL MiDaS v2.1)
  - `assets/depth/NOTICE.txt` — Attribution notices for MiDaS and Depth Anything V2
  - Standard AndroidX, Kotlin, Jetpack Compose, Protobuf, LiteRT/MediaPipe, Firebase, and Google Play Services components (mostly Apache 2.0)
- **KeyFlaw Application Code**: No open-source license file covers KeyFlaw's proprietary application bytecode (`com.ryn.keyflaw.*` and obfuscated classes) or visual assets.

## Repository Visibility & Distribution Guidance
- **Keep `vjumbo264/saltyflaw` PRIVATE** and use releases only for personal installation/testing until KeyFlaw's original author explicitly grants permission to publish modifications or redistribute modified builds publicly.
- Do not commit decompiled base KeyFlaw source/smali files or original APKs into git history (reference APKs live only as release assets in the PRIVATE repo `vjumbo264/saltyflaw-reference`, e.g. tag `keyflaw-1.6.0`).
- All SaltyFlaw original source files in `mod/src/` and attribution (`"Based on KeyFlaw"`) respect credit to KeyFlaw.

## Integrity & Gatekeeper Audit
- `com.angkin.keyflow.nativeverify.NativeIdentity` and `com.ryn.keyflaw.firebase.DuplicateAppGate` were already neutered/stubbed in the reference APK (`DuplicateAppGate` returns `false`; `NativeIdentity` returns static hash/KEK strings needed for local bundled asset access).
- `com.pairip.licensecheck.LicenseClient` has zero active callers in the reference DEX.
- `com.ryn.keyflaw.firebase.KeyflawGateManager.evaluateGate` enforces Firebase Remote Config force-update/kill-switch overlays; `F-000` neutralizes `evaluateGate` so rebranded builds work reliably offline and never show update-lock screens comparing `com.motionsalt.saltyflaw` version metadata against stock KeyFlaw config.
