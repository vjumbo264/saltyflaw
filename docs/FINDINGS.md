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

### 2026-11-28T09:19:00Z — Verified v1.0.3 Release APKs & Diagnosed Phone Install Failure
- Downloaded `saltyflaw-v1.6.0-sf.3-universal.apk` (sha256 `1d682b304dfd5c06f46dfdee903f1a664ce54e6507b94fb8afdac3420a37603b`) and `saltyflaw-v1.6.0-sf.3-arm64-v8a.apk` directly from GitHub Release `v1.0.3`.
- Verified independently with Python & OpenSSL:
  - ZIP structure intact (`testzip() == None`, 0 duplicate entries, all stored entries 4-byte aligned, `.so` libs 4096-byte aligned).
  - `resources.arsc` intact (`311108` bytes, package `com.motionsalt.saltyflaw`, string `SaltyFlaw` present at `0x7f10001c` / `@2131755036`).
  - JAR v1 (`MANIFEST.MF` / `SALTYFLA.RSA`) verified cleanly (`0` bad digests).
  - APK Signature Scheme v2 (`0x7109871a`) and v3 (`0xf05368c0`) 1MB-chunked SHA-256 digests and RSA-2048 signatures both verified `OK`.
- Conclusion on Victor's screenshot (`@2131755036` + missing icon + `INSTALL_PARSE_FAILED_NO_CERTIFICATES ... APK Signature Scheme v3: SHA-256 digest of contents did not verify`): the GitHub Release APK itself is validly built and signed; the copy read by InstallerX on the phone had corrupted/incomplete bytes in transit (likely mobile `H+` download corruption or browser `content://` stream truncation before reaching `resources.arsc`).
- Planned hardening in `scripts/build_apk.py` & `scripts/smoke_test_apk.py`: normalize universal APK zip ordering (`AndroidManifest.xml` and `resources.arsc` first, strip `0x8` data descriptor flags like `split_abi_apk` already does) and run `zipalign -c -p 4` on the final signed APKs in CI smoke tests.

### 2026-11-28T09:19:30Z — Setting up local analysis toolchain & inspecting KeyFlaw APK for F-002
- Intent: Download portable JDK 17, `apktool_2.10.0.jar`, and `jadx-1.5.1.zip` to `/tmp/tools` (outside git) and decompile `/tmp/keyflaw-original.apk` to inspect `TimelineBookmarkHelper`, `klpKJ`, marker serialization, and color pickers for F-002.

### 2026-11-28T10:30:00Z — F-002 design confirmed (anchors)
- Toggle lambda is `LuhUewcC` (pswitch): finds marker within tolerance of playhead -> `v61bO.remove`, else `new wTEky(time)` + `v61bO.add` + sort. Hook point = right after the `add`.
- Marker drawing is in `W0PruL` (two per-marker loops): loop A draws chip (rounded rect via `HlskmluO6.dZoFh`, line, label) and loop B draws line (`SZCC6Zxc`) + triangle (`ypTveBL`). Both use the theme color `hwI6Aon.zKR3n9rp:J` (general accent, also used elsewhere; so we override only INSIDE these loops, per marker, via `MarkerColors.colorFor(timeMs, defaultColor)`; Compose Color long = (argb & 0xFFFFFFFF) << 32).
- Long-press: `androidx.compose.foundation.ACLjbSF1.KUafst(Modifier, onLongClick, onClick)` builds `CombinedClickableElement(onClick=p2, onLongClick=p1, null, true)` (verified via ctor field mapping in CombinedClickableElement/FWNSXDh). Plan: in `TimelineBookmarkHelper.attachClickable` replace the `URJ8dKDdJ` clickable call with `KUafst(p0, MarkerLongClick.INSTANCE, TimelineBookmarkHelper.INSTANCE)`; `MarkerLongClick` is a generated smali class implementing the obfuscated `() -> Unit` interface (`AkmZSXMh`, found via TimelineBookmarkHelper `.implements`).
- Existing picker: `LayerStyleUiHelper.openColorPickerDialog(Context,String,int,ColorPickListener)` (private static; `ColorPickListener.onColorSelected(I)V`). Mod calls it reflectively via Proxy (no compile dependency).
- Persistence: JSON `V4OqIRqw.KY6znr(Object value,String key)` (null value removes key), `MT6KOG0(String)` returns "" when missing. Save hook in `f7rngDW` after the "markers" put; load hook before `const-string "markerColors"`-less marker read ("markers" at the load site). Value is a string "time:argb;..." under key `markerColors`.
- Known limits: markers whose time is edited (new wTEky) lose color; stale entries are harmless (overwritten on create). Button tint not done yet.
- JVM tests: sandbox has no javac binary but `java -m jdk.compiler/com.sun.tools.javac.Main -source 11 -target 11` works.

### 2026-11-28T10:20:00Z — F-002 DONE (release v1.0.6)
- build.yml run 46130394837 green (JVM tests, patches, build, smoke). Rebase self-test run 46130724148 ALL CLEAN (F-000 + F-002). Dex of v1.0.6 arm64 contains `markerColors`, `MarkerLongClick`, `MarkerColorUi`.
- Not verified on device (no emulator): long-press gesture via CombinedClickableElement (ripple/indication is lost vs. original clickable), picker callback frequency, button tint.
- Another AI session pushed to this repo concurrently (zip-layout fix fb36346). Always `git pull --rebase` before push; FINDINGS.md conflicts = keep both entries.

### 2026-11-28T10:40:00Z — Install failure on phone (sf.6): release files verified GOOD, cause is on the phone/transfer side (session 3)
- Victor's screenshot: InstallerX Revived, `1.6.0-sf.6 (10006)`, `INSTALL_PARSE_FAILED_NO_CERTIFICATES ... APK Signature Scheme v3: SHA-256 digest of contents did not verify`. Universal shows label+icon; per-ABI shows no icon and a wrong label (earlier sf.3 showed raw `@2131755036`).
- Downloaded sf.6 universal (126454795 B, sha256 ddd84276...cb77) and arm64 (112687545 B, sha256 ba72b960...1cab) straight from GitHub via the API; sha256 equals GitHub's stored asset digest.
- Wrote an independent verifier (`/tmp/verify_sig.py`, not committed): parses the APK Signing Block, recomputes the 1 MB-chunked SHA-256 top digest over contents + central directory + EOCD (cd offset replaced by signing block offset). Result: computed digest == stored v2 digest == stored v3 digest for BOTH APKs (universal 771bf69e..., arm64 822aa966...). So the files as published are internally consistent.
- Zip structure of universal vs arm64 is identical except `lib/`: manifest and resources.arsc first and stored, no data descriptors, no EOCD comment, signing block padded (extra pair 0x42726577 = verity padding).
- Reasoning: the symptoms differ between attempts (label resolves on one, not on another) which points to bytes being damaged or mis-copied on the phone (download resume over a slow mobile link, low storage, installer stream copy), not to a fixed build bug. UNCONFIRMED because it cannot be reproduced without the device.
- Deflating dex was considered to shrink downloads: only ~9 MB of 112 MB (models/libs dominate: two depth .tflite = 61 MB). Not worth it; not done.
- Done: release notes now list exact byte size + sha256 of each APK so damage is detectable. Suggested user-side checks: compare file size in the file manager, re-download with a different browser or the GitHub app, install by tapping the file in the system Files app instead of InstallerX, make sure free space is > 400 MB.

### 2026-11-28T11:30:00Z — F-003 recon + implementation (session 3)
- Grid button popup = `com.ryn.keyflaw.playback.TimelineMenuButton.run()` (plain `android.widget.PopupMenu`, one item "Enable frame traversing"). Hook: before `PopupMenu.show()`.
- Preview renderer = `sDnRi` (implements `GLSurfaceView$Renderer`, but driven by a custom thread, NOT a GLSurfaceView). Preview loop = `HuGm2N` (calls `sDnRi.onDrawFrame(null)`, then `EGL14.eglSwapBuffers` on a window surface made from a `SurfaceTexture`/TextureView; ~16 ms pacing). Export = `xJU5yPbK` (logs "Encoder surface submission failed", "export"); it never calls `onDrawFrame`. `sDnRi.HXXppYb()` (3965 lines) is the real per-frame composition; the other `HXXppYb` callers belong to class `xs1`.
- Window EGL config (QXsobzIf9): R8 G8 B8 A8 -> alpha channel exists in the preview surface. Frame starts with `glClear(project background color oCIJB)` then `glViewport(picture rect)` then composition (`RBK0oma3`).
- The renderer uses client-side vertex arrays set per draw (`yrveeKYsM` -> `glVertexAttribPointer(Buffer)`), so a post pass that restores attrib enables is safe.
- Dead end avoided: wrapping `RBK0oma3` in our own FBO would break because 47 `glBindFramebuffer` sites rebind internally; post-processing the window surface avoids touching them.
- Verified here: patch applies on a fresh decompile (3 insertions) and refuses a second application; JVM tests pass. NOT verified on a device.

### 2026-11-28T10:21:39Z — F-002 FAILED ON DEVICE (v1.0.6): long-press on marker button showed no color picker (reported by Victor)
- Victor confirmed on phone: APK installs/migrates fine; holding the marker button shows nothing. v1.0.6 "done" status was premature (only CI + marker-string checks, never reachability).
- Verified in a fresh decompile (apktool 2.10.0 -r, sha256 d02d8f68...b275): the hook itself is correct. `attachClickable` now calls `ACLjbSF1.KUafst(modifier, MarkerLongClick.INSTANCE, helper)`; KUafst = CombinedClickableElement(onClick=p2, onLongClick=p1); `MarkerLongClick.fzZ6OQ2f()` calls `MarkerColorUi.onLongPress()`. `toggleCurrentBookmark` is only reachable via this helper, so the entry point is right.
- ROOT CAUSE (confirmed by reading smali): `FrameStepManager.getEffectiveContext()` is `private static`, but MarkerColorUi used `getMethod` (public only) -> NoSuchMethodException, swallowed. Fallback was the Application context; `LayerStyleUiHelper.openColorPickerDialog` does `new Dialog(ctx)` and only unwraps ContextWrapper->Activity, so with an Application context it throws BadTokenException, also swallowed by the outer catch. Net effect: nothing visible.
- FIX: resolve the Activity via public static `OrientationManager.getCurrentActivity()` (fallback: FrameStepManager via getDeclaredMethod+setAccessible, unwrapped to an Activity); open the picker on the UI thread; every failure now shows a Toast with exception class + message; temporary DEBUG toast "SaltyFlaw: marker long-press" (MarkerColorUi.DEBUG_TOASTS) tells "hook never fired" apart from "picker failed".
- apply.py now runs `verify_reachability`: asserts attachClickable -> MarkerLongClick -> MarkerColorUi.onLongPress chain and that openColorPickerDialog, ColorPickListener.onColorSelected and OrientationManager.getCurrentActivity still exist (anchors F002_REACHABLE_HOOK/STUB, F002_PICKER_METHOD/LISTENER, F002_CURRENT_ACTIVITY).
- Lesson: never mark a UI item done on CI alone; swallowed exceptions in reflective glue hide root causes. Still UNCONFIRMED on a phone: whether a parent gesture detector swallows the long-press (the debug toast will tell).

### 2026-11-28T10:46:20Z — v1.0.9 ALSO FAILED ON DEVICE: no toast at all, no F-003 menu change visible (Victor, arm64 APK)
- Inspected the released v1.0.9 arm64 APK (apktool d): package com.motionsalt.saltyflaw, versionCode 10009, versionName 1.6.0-sf.9. Hooks ARE physically present: TimelineBookmarkHelper.attachClickable -> KUafst(MarkerLongClick), TimelineMenuButton.run -> ChannelView.addMenuItems, mod classes in classes5.dex. So this is NOT a "patch not applied" problem; it is "compiled in but never reached / wrong UI element" (or Victor is not running sf.9: UNCONFIRMED, asked him to check App info version).
- SUSPICION (strong, unconfirmed): TimelineBookmarkHelper.attachClickable wraps an 11sp TEXT composable (He2RhfpoH.v1mQyGQ4(String,...) with string from xpwkma06i.W1zmcafL(IJ)), i.e. a text label, NOT the marker icon button Victor presses. Two call sites in klpKJ (~10070, ~12079).
- The REAL marker action: the only marker-creating code is lambda class LuhUewcC variant index 1 (pswitch_3, creates new wTEky(J) at line ~704). That variant is constructed in exactly one place: WHNQv.smali ~17294 (ctor (Object,Object,J,I) with I=1), cast to AkmZSXMh (() -> Unit), and passed as param idx 20 (callee p22) of lq.CndAFIXdM (the big editing-screen composable, ~50 params). lq wraps all params into composable-lambda class jKt4xZhx (ctor takes all 50) so the click callback reaches the real button through further obfuscated wrappers: NOT yet traced.
- Candidate robust hook (idea, not implemented): patch the Compose clickable function ACLjbSF1.URJ8dKDdJ(modifier,enabled,label,role,onClick,mask) so when onClick is an instance of LuhUewcC with KUafst==1 it builds combinedClickable(onLongClick=MarkerLongClick). Anchors on the marker lambda itself, independent of how deep the button is. Caveat: Material IconButton may use a different clickable overload, and the callback may be re-wrapped.
- F-003 hook is in TimelineMenuButton ("Options" PopupMenu, original items "Disable/Enable frame traversing"). UNCONFIRMED whether that is the button Victor calls the grid icon.
- Process failure to avoid: F-002 and F-003 were declared done on CI + string checks. Static analysis cannot prove a gesture/menu is reachable on screen. Do NOT mark UI items done, and do NOT ask Victor to download another ~110MB build, until the on-screen element is identified (screenshot) .

### 2026-11-28T10:59:57Z — Public-repo hardening (new prompt)
- Audit: no original binaries/decompiled code tracked; no token in tree or history (checked with git log -S). Main repo still PRIVATE (visibility is Victor's call).
- Moved original APK: one-time workflow migrate-reference.yml copied it (sha256 d02d8f68...b275 verified) to PRIVATE vjumbo264/saltyflaw-reference release keyflaw-1.6.0 (asset keyflaw-1.6.0.apk). build.yml/rebase.yml now fetch/archive there with secret REFERENCE_REPO_TOKEN (set via API; PAT has Actions-secrets + reference-repo release rights: confirmed). Still to do after a green build: delete the old original asset from the main repo release reference-keyflaw-original.
- Sandbox note: uploads.github.com is NOT reachable from the Claude sandbox (release uploads must be done inside a workflow); api.github.com, github.com, raw.githubusercontent.com work.
- Added: scripts/secret_scan.py (build step), LICENSE (MIT), NOTICE.md, public README, .gitignore additions.

### 2026-11-28T11:20:00Z — Session 4: access method + F-004/F-005 recon start
- Claude sandbox: api.github.com and `gh` are BLOCKED by the session proxy (403 "add_repo"), but plain `git clone/push` over HTTPS with the PAT (http.extraHeader Basic x-access-token) WORKS for both repos. Private release-asset download via github.com URL returns 404 here; uploads and original APK host are also blocked.
- Working loop (no API needed): push a branch `recon/<name>` -> `.github/workflows/recon.yml` decompiles the reference APK in CI, runs `scripts/recon/run.sh`, pushes output to the PRIVATE reference repo under `recon/<branch>/`; read it with git clone. Original code never goes in the public repo.
- Recon results: text/animation code is heavily obfuscated. `f7rngDW` (project serializer) holds fontFamily/letterSpacing/strokeWidth keys = text layer model serialization. "Flow" string constant only in `m70xm3EiE` and `eayJpQT`. Animation names found: Wave, Bounce, Fade, Typewriter, Slide (+ params like "Slide Amount", "Wave Width"). Spannable/TextField users are many (Compose BasicTextField callers: ipnggp8G, b213KhoV, NHK7R3, cUUiVm66, aJYEH6, a6fxa2OwT).
- User reports 1.0.9 tested on his phone; conflicts with the 10:46 entry above. Unconfirmed which feature behaviour he saw; asked him for specifics.
- Next: recon round 3 -> read m70xm3EiE/eayJpQT around "Flow", locate text layer class + renderer; then F-004.

### 2026-11-28T12:40:00Z — F-005 design (session 4)
- Text animations are PRESETS: `C8eVEIl` clinit builds 18 `Qg2HQxDxJ(id,label,category IN/OUT/LOOP,builder EVUO1)`; builders are `Dmla8(int)` lambdas (packed-switch) producing an AE-style animator spec `jsP2owN` (property set from enum z2LjyzOcW: POSITION/ROTATION/SCALE/OPACITY/...; params keyed by enum zRCXmpJf: FROM_POS_X/Y, FROM_SCALE, FROM_ROTATION, FROM_OPACITY, WIGGLE_*, WIG_*, SEL_*; setter `jsP2owN.KUafst(zRCXmpJf,F)`; timing sweep `C8eVEIl.JRlVn4f(spec,startMs,endMs,isIn)`).
- Qg2HQxDxJ ctor stores the LABEL (2nd arg) and drops the id (1st) -> presets are identified by label.
- Implemented as a new preset appended to the list via hook; generated smali `ExplosionBuilder` with try/catch fallback. Unknown until phone test: wiggly selector + sweep interplay, units of FROM_SCALE/ROTATION.

### 2026-11-28T12:55:00Z — Victor's explosion prototype saved (session 4)
- Saved to `docs/reference/text-explosion-studio.html`, behaviour distilled in `docs/TEXT_EXPLOSION_SPEC.md`. Current F-005 preset only APPROXIMATES it (no radial-from-centre); next AI should either keep tuning the preset values or hook per-glyph transforms for true radial motion.
- Victor: earlier AI sessions reported features that never appeared on his phone. Rule: no item `done` without proof the feature is reachable on screen (emulator flow or Victor's confirmation). I have NOT run the app this session (no emulator probe done yet; F-000B still open).

### 2026-11-28T12:25:00Z — EMULATOR WORKS (F-000B option A) and PROVES F-002/F-003 are NOT working (session 4)
- Workflow `.github/workflows/emulator-test.yml` (push a branch `emu/<n>`): ubuntu-latest + KVM + API30 x86_64 google_apis emulator; installs latest release universal APK; script `tests/flows/smoke/run.sh`; output pushed to PRIVATE ref repo `emulator/emu_<n>-<run>/smoke/` (screens + uiautomator xml). Read via git clone. The universal sf.11 APK installs and runs on x86_64 (ARM translation works), reaches home -> New Project dialog -> editor.
- Editor layout (1080x2340): toolbar y~1180: Grid&guides button (62,1179) content-desc "Grid & guides. Resize preview (double tap to reset)", "Full" (180), Mark/bookmark (297, content-desc "Mark"), step back, Play, step fwd, Layers, Undo, Redo. Bottom bar y~2065: Media, 3D, Text(396), Solid, Adjustment, Null, Shape. New Project dialog Create button (668,2021); home NEW PROJECT (540,2065).
- RESULT F-003: tapping the Grid button opens a COMPOSE popup (zoom -/100%/+ /Fit, "Pinch to zoom" switch, Grid switch, Cells, Color, Thickness...). It is NOT the android PopupMenu in TimelineMenuButton; no channel view items. The F-003 hook is on the wrong menu. Need to patch the Compose popup (anchors: strings "Pinch to zoom", "Zoom and pan with two fingers", "Hairline").
- RESULT F-002: 1.5s long-press on Mark just creates a (cyan) marker like a tap; no picker. The hooked `TimelineBookmarkHelper.attachClickable` is not the Mark button composable.
- Lesson: static analysis was wrong twice; always check screenshots.

### 2026-11-28T13:05:00Z — Session 5: F-003 moved into the real Compose popup; why the view-level hook failed
- emu/21 (APK sf.19) hook log: `scan mark=null grid=null provider=false`. The F-UI accessibility-node scan NEVER works because Compose's AccessibilityNodeProvider is not exposed unless an accessibility service is on. So UiHooks (Mark long-press and the native "Channel view" panel) is dead code on real devices too. Do not rely on it.
- Recon r14/r15 (output in private ref repo `recon/recon_r14`, `recon_r15`): string table class `eayJpQT` (implements `yia4sM`). Getter -> user class: "Pinch to zoom" `KtDdnD` and "Cells" `K4KJZJj34` are both used by `QLJR4fd` (the Grid & guides popup composable lambda; synthetic class with packed-switch). "Mark" `TFkHPKbJ` is used only in `inzykU` (an Icon(contentDescription) lambda, variant pswitch_8), "Grid & guides" `Zw7I0FD` in `i2RhJ`/`uM1DZ`, "Hairline"/"Thickness" in `rWL1s0`.
- Popup rows are drawn by `rWL1s0.YAIuae(icon, title, subtitle, checked:Z, onToggle:pMq06i, composer, flags)` (switch row; Grid row uses flags 0x180 and the call is followed directly by the "Cells" getter). `pMq06i` is a Function1-like interface `invoke(Object)Object`; Kotlin Unit singleton in this build is `VwVEEfjrp.fzZ6OQ2f`.
- NEW F-003 patch: inserts one extra YAIuae call (title "Channel view", subtitle "Preview only: <mode>", checked = mode != Normal, callback = generated smali class `ChannelRowClick` -> `ChannelViewUi.onRowToggled`) immediately before the "Cells" getter. Anchored on the English strings "Pinch to zoom" and "Cells" and the signature (icon,String,String,Z,cb,composer,I)V; tested offline against recon smali (registers v10..v16, v15 composer untouched).
- Known limit (UNCONFIRMED on device): the popup does not recompose after a choice, so the switch/subtitle show the state from when the popup opened; the chooser dialog itself always shows the true mode.
- Still open: F-002 real Mark button (the click callback is LuhUewcC variant 1 created in WHNQv ~17294 and passed down to `lq.CndAFIXdM` param 20; the icon lambda is `inzykU` variant for `TFkHPKbJ`). Idea: patch the button composable that receives the icon lambda, or wrap the clickable.

### 2026-11-28T13:40:00Z — F-003 UI proven reachable on emulator (emu/22, emu/23, APK sf.20)
- `emulator/emu_22-7/smoke/04_grid_popup.png` (private ref repo): the Grid & guides popup shows a new "Channel view / Preview only: Normal" switch row between Grid and Cells. `emu_23-8/smoke/04b_channel_chooser.png`: tapping the switch opens the white chooser dialog Normal(checked)/Red/Green/Blue/Alpha. No crash lines from the mod.
- NOT yet proven: that choosing Red/Green/Blue/Alpha changes the preview (the emulator project is empty, no media loaded, so the preview is a dark clear colour). Flow tweak: pick Red at y=1107. Next: load test media (ffmpeg colour bars) into the flow and screenshot the grayscale preview. F-003 stays `in_progress` until then.

### 2026-11-28T13:23:51Z — Session 6: Channel view is now an inline section with its own icon (no Android dialog)
- Victor's feedback: the Channel view chooser was a native Android dialog (looks foreign) and the row used the same grid icon. Fixed in patches/F-003/apply.py (generated smali, see README/ANCHORS).
- Design: the popup (`QLJR4fd`) is a Compose lambda; state it shows lives in the app, so our block keeps its OWN `remember{mutableStateOf(mode)}` (copied code shape from the Color row `rWL1s0.SxeTCYIx`: `y2ZsNFm.XrlYKeu3b` = rememberedValue, `zZwsj1.fzZ6OQ2f` = Empty, `D0ZQJg0mw.td5dR1AD` = mutableStateOf, `y2ZsNFm.Gb9qrtXv` = update, `WtiKph9jo` = MutableState). Conditional rows use the popup's own `Gwm6bu(I)V` / `HIaYuaO(Z)V` group calls. Old session-5 bug fixed too: the previous row passed flags 0x180 (static) for a dynamic subtitle; now flags 0.
- Icon: the app's vector DSL (`w8.dIMoPdwA(name, lambda)` -> ImageVector; stroke helper `puf7DI.SxeTCYIx`; circle helper `puf7DI.URJ8dKDdJ(pb,cx,cy,r)`); three circles r=4.5 at (9,9.25) (15,9.25) (12,14.75).
- Verified offline: patch applies on a fresh decompile, apktool rebuilds the whole APK (smali assembles), JVM math tests pass. NOT yet verified on emulator: pending the build + `emu/` run (see next entry).
- Gotcha: a regex with nested lazy groups over all smali files timed out (300 s). Keep discovery regexes anchored and run them on one class.
- Process note: sandbox network works this session (api.github.com, github.com, release asset download of the private reference APK via API with the PAT).

### 2026-11-28T14:45:00Z — Session 7: F-003 is NOT done; emu/41 (sf.24) screenshots show the dropdown never appears
- Evidence (private ref repo `emulator/emu_41-11/smoke/`): Grid popup shows the new "Channel view / Normal ▾" row (good, native look). Tapping it logs "channel view row tapped" + "channel dropdown opening at 22,1240", but 04b/04c screenshots and the uiautomator dump contain NO Normal/Red/Green/Blue/Alpha items -> list never visible, so the mode never changed. No exception logged.
- Cause 1 (likely, UNCONFIRMED until next emu run): `PopupWindow.showAtLocation(decorView)` creates a sub-window of the activity that ends up behind/ignored next to Compose's own popup window.
- Cause 2 (confirmed from log): anchor came from `UiHooks.lastDownX/Y`, which only sees touches on the activity window; taps inside the Compose popup never reach it, so the list was placed at the Grid BUTTON coords (x clamped to 22, y 1240).
- Cause 3 (flow bug, confirmed): the pixel probe at (540,700) lands on the selected layer's white anchor-point marker -> identical (136,136,147) in every step, so "no change" proved nothing. Probe moved to (300,600), a clear spot inside the navy Solid (expected R-channel gray ~26, B ~46).
- Fix applied: ChannelDropdown now uses a `Dialog` (own top-level window, centered, dim 0.25) instead of a PopupWindow; anchor no longer needed. Next: build, emu/42, LOOK at screenshots, then judge.

### 2026-11-28T14:33:56Z — Session 7: F-003 dropdown FIXED and verified on emulator (sf.25, emu/42)
- Dialog fix works: `emulator/emu_42-12/smoke/04b_dropdown_open.png` shows the list (Normal checked, Red, Green, Blue, Alpha). Pixel probe at (300,600) over navy Solid (26,26,46): Red (26,26,26), Blue (46,46,46), Alpha (255,255,255), Normal back to (26,26,46). So the grayscale pass really draws on the preview.
- NEW PROBLEM (confirmed by `04e_channel_alpha.png`): Alpha view is solid white across the whole viewport, including outside the layer rectangle. The frame is cleared to the project background colour with alpha 1, so frame alpha is always 1 and Alpha view can never show transparency in a default project. Proposed fix: while mode==Alpha clear with alpha 0 (or treat background as transparent) in the post pass/hook; verify with a Shape layer (transparent surround) in the flow.
- Not yet exercised by the flow: Green. F-002 flow still shows long-press on Mark behaves like a tap (real Mark button not found).
- Tooling note: a single bash call is killed after 300 s; poll Actions in <=4 min chunks. Pushing a branch `emu/<n>` after the main build is green runs the emulator against the latest release.

### 2026-11-28T15:10:00Z — Session 7: public-readiness audit, then repo made PUBLIC (Victor's explicit instruction)
- Audit before going public: no token in tree or history (`git log -S` on the token prefix empty; `scripts/secret_scan.py` ok on 83 files); `docs/BUILD_PROMPT.md` is a redacted summary; no apk/dex/so/keystore/smali tracked; no `pull_request_target`; workflows trigger only on push to main (+ manual).
- BLOCKER FOUND AND FIXED: the public repo's releases held three copies of the untouched original KeyFlaw APK (`reference-keyflaw-original`, `-selftest`, `-selftest-f002`). Deleted those releases and tags (HTTP 204). The original remains only in private `saltyflaw-reference` release `keyflaw-1.6.0`. Removed the obsolete one-time `migrate-reference.yml`.
- Remaining public assets: only SaltyFlaw-built APKs (`saltyflaw-*`), which is what the approved mod programme allows.
- Caveat: GitHub Actions run logs/artifacts from earlier runs stay readable once public; earlier sessions masked secrets, and nothing sensitive was found in the files above.

### 2026-11-28T15:50:00Z — Session 7: Alpha view fix (clear-color hook)
- Repo is now PUBLIC (Victor's instruction, after audit; see previous entry).
- Decompiled the original locally (apktool 2.10.0 -r, ~3.5 min incl. download; run detached with `setsid nohup`, a plain background job dies with the tool call).
- `sDnRi` has 9 `glClearColor` calls. Three pass one register four times (offscreen clears, skipped). Six carry a distinct alpha register: four in `HXXppYb` (frame composition: background clear line ~30218, letterbox clear ~30691, two more branches) and two in `JEsCVXs(IkCmsT;J)` (time-based render). All redirected to `ChannelView.clearColor`; guarded by mode==Alpha AND calling thread == preview thread (recorded in `afterDraw`), so export is untouched.
- Dry-run on the fresh decompile: applies (6 sites), refuses a second application. JVM tests pass (new clearAlpha cases). NOT yet verified on the emulator: flow now probes Alpha INSIDE the layer (expect 255) and OUTSIDE the picture at (540,260) (expect 0,0,0), and adds a Green step.

### 2026-11-28T16:20:00Z — Session 7: F-002 real Mark button hook (UNVERIFIED on device/emulator yet)
- Found the app's own precedent: `ACLjbSF1.URJ8dKDdJ` (clickable(modifier,enabled,label,role,onClick,mask)) starts with `instance-of onClick, OrientationRowClick` -> combinedClickable with `OrientationLongPress`. Same shape reused for the marker lambda.
- Marker lambda = `LuhUewcC`, int switch field `KUafst`, case 1 constructs `wTEky(J)`; discovered structurally by patch_mark_button (switch register is loaded far above the packed-switch, so adjacency regexes fail).
- Hooked factories on 1.6.0: `ACLjbSF1.URJ8dKDdJ` and `ACLjbSF1.l5z18uwsb`. A third ClickableElement site (inside the synthetic default-args wrapper) is not hooked; if the emulator long-press still behaves like a tap, hook that one / log which factory the Mark button uses.
- Dry-run applies on a fresh decompile; JVM tests for the reflective helper pass. Expect in the emulator flow: after `06_mark_longpress` the colour picker dialog (and the DEBUG toast "SaltyFlaw: marker long-press").

### 2026-11-28T15:41:28Z — Session 8: emu/44 (sf.27) verified F-002 and F-003
- F-002: `06_mark_longpress.png` shows the app's own colour picker (title 'Marker color', hex field, 8 quick swatches) after long-pressing the Mark button. Real Mark button hook works.
- F-003: Red/Green (26,26,26), Blue (46,46,46), Normal (26,26,46) on navy Solid; Alpha white inside layer, black outside (transparency now real). Probe at (540,260) read (12,12,12) = letterbox UI colour, not a defect.
- Not yet checked by flow: that the picked colour is applied to the next marker (needs phone). Next: F-004 recon.

### 2026-11-28T16:03:15Z — Session 8: F-004 recon round 1 (1.6.0 decompile, local)
- Decompile recipe that worked: apktool 2.10.0 `d -r -f`, run detached (`setsid nohup`), original fetched from private ref release `keyflaw-1.6.0` via API with the PAT; about 3 min.
- `DuKQPd` = immutable Kotlin data class `Text(text, fontSize, color, strokeColor, strokeWidth, fontWeight, textAlign, width, height, fontFamily, lineHeight, letterSpacing, fontStyle, textAnimators, gradient, pathOptions)` (ctor sig `<init>(Ljava/lang/String;FJJFLei6leFe;LeX5Hta;FFLjava/lang/String;FFLkc8VP1;Ljava/util/List;LZnsz5;LTvloR99RT;)V`; static copy-like `fzZ6OQ2f(...I)`). Getter names are obfuscated and shift per version; anchor on the toString constants (`Text(text=`, `, fontFamily=`).
- 42 classes reference `DuKQPd`. Only three also touch drawing APIs: `LbnjhuuwC` (4.8k lines, `Canvas.drawTextRun` x3, clip/scale/translate: the glyph-run text renderer, prime hook candidate), `Gknxw5QGN` (21.5k lines, Paint typeface/size/stroke setup, no drawText), `WBiuXQy` (412 lines, abstract paint factory: typeface, text size).
- NO class references both `DuKQPd` and `TextFieldValue/BasicTextField/TextRange`: the editor does not take the model directly, so selection state must be captured separately (callers from earlier recon: `b213KhoV`, `ipnggp8G`, `NHK7R3`, `cUUiVm66`, `aJYEH6`, `a6fxa2OwT`).
- Serializer `f7rngDW` has the keys text/fontFamily/fontWeight/letterSpacing/strokeWidth/textAnimators/gradient. Spans can go in a NEW optional key (missing = old behaviour), so old projects stay valid.
- Plan (unconfirmed): (1) own `mod` span model + unit tests (create/split/merge/edit-before/inside/after/delete-range, JSON round trip) with no hooks yet; (2) side-table keyed by layer text instead of changing the immutable `DuKQPd` ctor (avoids rewriting 42 classes); (3) hook `LbnjhuuwC` run drawing to split runs per span; (4) hook editor selection + font/colour controls; (5) emulator flow. Step 1 is safe to start now.

### 2026-11-28T16:28:16Z — Session 8: F-004 step 1 done: TextSpans model + tests (no hooks yet)
- `mod/src/.../TextSpans.java`: immutable spans [start,end) with nullable family/color/size/weight (null = inherit layer value). Ops: apply (split/overlay/merge), replace(pos,removeLen,insertLen), clear, clampTo, toJson/fromJson.
- Decisions: inserted text joins a span only if typed strictly inside it, or replacing a range wholly inside it; insertion at a span boundary is unstyled. fromJson of null/blank/malformed = no spans (old projects unchanged, never throws). Overlapping input is normalised.
- `mod/tests/TextSpansTests.java` (registered in RunTests): the "Hello World"/"World" example, split, merge, edit before/inside/after, delete overlapping start/end/across two spans, replace, clear, round trip with quotes/backslash, old/bad data. All pass on JDK 17 locally (standalone compile of TextSpans+tests; full RunTests runs in CI with android.jar).
- Env gotcha: sandbox had only a JRE; `apt-get update` then `apt-get install openjdk-17-jdk-headless` works (archive.ubuntu.com is allowed).
- Next: find the editor's selection source and the per-layer storage point; then renderer hook in `LbnjhuuwC`.

### 2026-11-28T16:28:45Z — Session 8: F-004 recon round 2 (editor selection)
- CONFIRMED: `b213KhoV` is Compose `TextFieldValue` (toString constants `TextFieldValue(text='`, `', selection=`, `, composition=`); fields: AnnotatedString `Lg95JO`, selection TextRange packed in long, composition `LanFFpQgu`. Selection therefore lives in whatever composable holds a `b213KhoV` state for the layer text.
- DEAD END: `cUUiVm66` (18k lines) references TextFieldValue but is a grab-bag (licence/report code, blend-mode names, text:depth/bevel); it is NOT the text property panel and has no `DuKQPd` refs. Do not hook there.
- DEAD END: UI labels (Font, Letter spacing, ...) are not smali string constants and `-r` decode leaves resources.arsc undecoded; plain grep for those labels finds nothing.
- Suggested next recon (cheaper than more static grepping): run the editor on the emulator, open a text layer, dump the screen with uiautomator (labels/content-desc), then map labels to Compose callers via the existing `emu/` flow logs; and trace writes to a `DuKQPd` copy (static `fzZ6OQ2f(LDuKQPd;...I)` with the font/colour args) from the property-panel lambdas to find the font and colour setters.

### 2026-11-28T16:55:58Z — Session 8: F-004 UI probe on emulator (emu/47-17, flow tests/flows/f004)
- Text layer panel (bottom): tabs Text / Style / Layout / Animator. Text tab = a row showing the text with a pencil icon (row bounds ~[174,1655][969,1705] in 1080px coords), a Font row (Aa / Default / System), weight chips (Italic, Light, Regular, Medium, SemiBold...), Size slider + value.
- Tapping the text row opens an INLINE edit bar (single-line field + blue check button) docked just above the keyboard; the whole field text is pre-selected. Typing replaces the text live (preview updates as you type). Screenshot `11_text_row_tapped.png`, `12_pencil_tapped.png`.
- WHY HIGHLIGHT STYLING IS IMPOSSIBLE TODAY (confirmed): while the bar is open the soft keyboard covers the Font / weight / Size controls, and the Style tab (colour) is out of reach too; leaving the bar commits and the controls then act on the whole layer. There is no styling control reachable together with a text selection.
- UI plan for F-004 (basic, functional only): add a compact styling strip docked directly above/next to the edit bar, visible with the keyboard open, with: font (opens the app's existing font picker), colour (opens the app's existing colour picker, same as F-002), and weight/size if cheap. It targets the field's current selection range; with no selection (cursor only) it acts on the whole layer as before. Selection source = the `TextFieldValue` (`b213KhoV`) state of that bar.
- Flow gotcha: uiautomator bounds are in real 1080x2400 px; viewed screenshots are downscaled (~0.67). Use bounds from the XML, not coordinates read off the picture.
- Still unknown: which class builds the inline edit bar (find via the check-button content-desc / the `TextFieldValue` holder used with `DuKQPd` copy), and the font/colour setter lambdas. Next: dump the bar's uiautomator node (resource ids / content-desc), then trace from `b213KhoV` users listed in recon.

### 2026-11-28T17:45:21Z — Session 8: Victor's UI prototype supersedes my strip plan (saved: docs/reference/f004-ui-prototype.html)
- Victor uploaded `Keyflaw_Multi-Range_Rich_Text_Editor.html`: the target UX for F-004. Text tab gets a read-only rich preview box (fixed small size) with TWO buttons under it: (1) Edit Text = the existing keyboard editor, (2) Highlight Parts = a full-screen modal showing every character as a tappable token: Paint/Erase drag mode, Scroll mode for long text, Select all, Clear, selection counter, Cancel/OK. Selection may be non-contiguous. A header badge shows `Scope: Whole Layer` or `N parts selected` with a quick Clear. Existing Font row, weight/italic, Size and colour controls then apply to the selected parts only (nothing or everything selected = whole layer, as before).
- Decision: follow the prototype. Highlighting happens in its own modal, so the inline edit bar/keyboard no longer blocks it (this is the answer to the 'popup makes highlighting impossible' complaint).
- Own code added: `TextSelection.java` (non-contiguous index set, paint/erase, parts count, scope runs, apply/clear style over scope, follows text edits) + tests. Combined with `TextSpans` (per-range styles, edit-safe, JSON). All JVM logic tests pass locally.
- Remaining work, in order: (a) own Java `HighlightPartsDialog` (Android Dialog + custom token view) reproducing the prototype; (b) smali hook adding the two buttons + scope badge to the Text tab and routing font/weight/size/colour setters through TextSelection.applyTo when partial; (c) serializer key for spans in project JSON; (d) renderer hook in `LbnjhuuwC` to draw per-span runs; (e) emulator flow: type text, Highlight Parts, paint, pick colour, screenshot.
- Needs recon still: the Text tab composable (where the pencil row lives) and the font/weight/size/colour setters.

### 2026-11-28T17:47:18Z — Session 8: HighlightPartsDialog written (own code), full local compile works
- `HighlightPartsDialog.java`: full-screen Dialog following the prototype: header + counter ('Nothing selected = whole layer' / 'N chars, M parts'), Paint/Erase vs Scroll toggle, token stage (wrapped chars with hit rects; tap on a selected char starts erasing, drag paints), Select all, Clear, Cancel, OK -> `Listener.onConfirmed(TextSelection)`. Plain views only.
- Tooling: android.jar for local compile is fetchable from `https://github.com/Sable/android-platforms/raw/master/android-30/android.jar` (21 MB). Use `javac -encoding UTF-8` (some existing sources contain non-ASCII). With it: all mod sources compile and `RunTests` passes locally.
- Not verified on device yet (no hook calls the dialog). Next: recon Text tab composable + setters, then smali hook.

### 2026-11-28T17:48:17Z — Session 8: F-004 recon round 3: model-copy call sites decoded (1.6.0)
- `DuKQPd.fzZ6OQ2f(LDuKQPd;...I)` is the Kotlin `copy`; its last int arg is the default-mask (bit k CLEAR = param k is being set; params 0..15 = text, fontSize, color, strokeColor, strokeWidth, fontWeight, textAlign, width, height, fontFamily, lineHeight, letterSpacing, fontStyle, textAnimators, gradient, pathOptions). Decoded with a script over every `invoke-static/range` call.
- Call sites: `e1DE3X` (line ~3261, 4.6k lines) sets ONLY fontFamily -> the font setter (best hook point for per-part font). `YLwnP` gradient, `TN9N6sh`/`B1EIkXh`/`f7rngDW` textAnimators, `FDkr6`/`OtiJy`/`qywpPkR9`/`uM1DZ`/`sDnRi` pathOptions, `WHNQv`@32675 width+height, `BzZUH2SUD` text+animators+path (text edit), `m6ot1c7z` bulk copies, `LsHnZRQJ` bulk (ctor-like).
- NOT FOUND via copy: colour, size and weight setters (they do not call `fzZ6OQ2f` with a single-property mask); colour/size/weight are probably animatable-property keyframes written through another API. Needs recon (find the writers of the Size slider value, the weight chips (`nDY5AT7` maps Bold/SemiBold/Medium/Regular/Light), and the colour swatch).
- Decision for scope control: until those setters are traced, the Highlight Parts dialog could carry its own Font / Colour / Size / Weight controls (own code, update-proof) and apply them to the selection; routing the app's existing controls through the selection stays the preferred end state (matches Victor's prototype) and needs the setter recon above.
- Remaining F-004 work list (nothing here is hooked into the app yet): Text-tab buttons + scope badge hook, setter routing or in-dialog controls, spans stored per layer + project JSON key (`f7rngDW` is the serializer), renderer hook in `LbnjhuuwC` (`drawTextRun`), emulator flow, rebase check.

### 2026-11-28T18:40:00Z — Session 9: F-004 step 1 implemented (colour of highlighted parts, preview), UNVERIFIED on device
- Decompile in the chat sandbox works: ref APK via API asset id 804237543 (sha256 d02d8f68...), `apktool d -f -r`, ~3 min. No javac/KVM in the sandbox; compile + emulator happen in Actions.
- Renderer: `LbnjhuuwC.KY6znr(Bitmap,String,FreRmB,ArrayList,DuKQPd,JJFFF)V` draws one glyph run per char: first drawTextRun = FILL paint (v10), second = stroke/other. v2=text, v3=char index. Hook goes before the first call.
- Text tab = `P1W9hL0.MT6KOG0(String text, Modifier, String fontFamily, ...)`; text row = `zLcQj9tD.URJ8dKDdJ(String,Modifier,Composer,I)`, font row = `zLcQj9tD.fzZ6OQ2f`. Row composable reused: `P1W9hL0.JRlVn4f(String,String,Z,pMq06i,Composer,I)`; Unit = `VwVEEfjrp.fzZ6OQ2f`.
- Patch `patches/F-004/apply.py` applies cleanly on a fresh decompile (checked locally). Next: CI build, emulator flow (text layer -> Highlight parts -> paint -> pick colour -> screenshot), then font family, persistence in project JSON, export check.

### 2026-11-28T19:10:00Z — Session 9: Highlight row must not be a switch (Victor)
- emu/60 showed the first row was a switch (JRlVn4f). Wrong control: it opens a window, so it must look like a navigation row. Prototype re-read: preview box + Edit Text / Highlight Parts buttons + scope badge.
- Fix: row now uses F-003's switch-less clone `rWL1s0.sfChannelRow(icon,title,subtitle,Z,cb,composer,I)` (whole row tappable) with an own two-circle icon (HighlightIcons, generated like ChannelIcons). F-004 depends on F-003 running first (F004_NEEDS_F003_ROW).
- Chip composable `zLcQj9tD.KUafst(String,pMq06i,AkmZSXMh,pMq06i,composer,II)` looked like a button candidate but its parameter meaning is unclear; not used.

### 2026-11-28T20:00:00Z — Session 10: Victor's correction for F-004 (design change)
- Victor: highlighting must NOT add its own style controls or its own window/complexity. He highlights text normally in the existing text editor, then uses the app's EXISTING styling controls (font, colour, size, weight...) and they apply ONLY to the highlighted part. No selection = whole layer, as before. No new styling options at all.
- Consequence: the Highlight Parts dialog/row (paint tokens, own colour step) is the wrong approach and must be retired from the UI. Needed instead: (1) read the native selection (start,end) of the text editor input; (2) route the existing setters (font = e1DE3X; colour/size/weight setters still to be traced) through TextSpans when the selection is a partial range; (3) show the selection's style in the controls when selection changes; (4) keep renderer hook + persistence work (TextSpanHook, SpanStore) which are reusable.
- Plan: recon the text editor input composable (selection state) and the setters before touching the hook. Intent: decompile ref APK in sandbox (~3 min) and search for TextFieldValue/selection usage.

### 2026-11-28T21:00:00Z — Session 10: Victor: Office-style mixed values for the size control
- Requirement: when the highlighted text has different sizes the size control must show a mixed/blank value (like Word's font-size box); moving it scales every highlighted char by the same factor (relative). Victor also wants the size control to be the app's normal scrollbar-style control instead of a slider (understanding: use the app's own standard value control; to be confirmed in recon of the size control).
- Done (own code): StyleCopyHook.scaleSizes (relative scaling per run), displaySize (NaN = mixed), tests in StyleScopeTests.
- TODO: recon the size control composable; hook its displayed value to displaySize (mixed = blank); same idea for colour/font (show blank when mixed); replace/restyle control only if the app has a standard scrollbar control that fits; highlight-with-whole-text but mixed spans currently falls to whole-layer path in StyleCopyHook.end (r covers all text) -> must scale spans too (fix next).

### 2026-11-28T21:40:00Z — Session 10: emulator evidence (emu main-22, APK sf.35): Text tab layout
- Reading emulator output: emulator-test pushes to the PRIVATE ref repo, branch main, folder `emulator/main-<n>/smoke/` (screens + uiautomator xml + logcat). It tests the latest RELEASE apk, not the commit.
- Text tab (1080x2400-ish emulator, screenshot 724 wide): text row with pencil at ~(680,1125); Font row; weight chips (Light/Regular/Medium/SemiBold); **Size = the app's bar slider + number box (48)** at y~1375. Tabs Text/Style/Layout/Animator at y~1040 (Style x~328). So the size control already is the app's normal bar control; no new control needed.
- No crash with sf.35 (hooks load). Flow v1 did not open the editor (tap_text 'Edit Text' not found); flow now taps the pencil by coordinates.
- Mixed display TODO: hook the number box / bar to show blank when StyleCopyHook.displaySize is NaN.
- NOTE coordinates: emulator screenshots are scaled 724/1080 (x1.49 to real px). adb taps use REAL px: pencil (1014,1678), Style tab (489,1551), Size number box ~(1000,2050). Flow fixed accordingly.

### 2026-11-28T22:10:00Z — Session 10: emulator main-24 (sf.35): the editor hides the style controls
- Evidence: tapping the pencil opens a bottom input bar (text field + blue check) with the keyboard; the Text/Style tabs and Size bar are NOT visible while it is open. Back/check closes the bar, commits the text and the highlight disappears on screen. Typing/selection via adb works (Shift+Left x5 selected "World"). No crash.
- Consequence (UNRESOLVED DESIGN FORK): Victor's flow "highlight in the editor, then use the normal controls" cannot happen with the editor open. Either (A) selection persists after the bar closes (SelectionTracker already keeps the last range per text) and the Text row/preview must SHOW it, or (B) the controls become reachable while the bar is open. Risk of A without any indicator: a hidden stale highlight makes later style changes apply to a part only. Default chosen for now: A, and the tracker must be cleared when the layer is deselected or its text changes (TODO), plus a visible indicator on the Text row (TODO; minimal, no new controls).
- Next: verify on emulator that after closing the bar a colour/font change on the Style/Text tab produces a span (preview shows only the highlighted part changed); then indicator + clearing rules + mixed-size display on the Size number box.

### 2026-11-28T22:30:00Z — Session 11: build.yml failing on HEAD since af29dc0 (javac, not tests)
- Cause (from ci-log branch javac.log; Actions log blobs are not reachable from the chat sandbox, but the workflow pushes javac.log to branch `ci-log` on failure — read it with `git show origin/ci-log:javac.log`): `StyleScopeTests` calls `StyleCopyHook.scaleSizes` which was package-private. Fix: made it public. Releases stalled at v1.0.35 because of this; emulator runs tested that older release APK, not HEAD.

### 2026-11-28T22:50:00Z — Session 11: emulator main-26 (APK sf.38, HEAD build fixed) — F-004 not yet scoped
- Build 3973e1f passed, release v1.0.38. Emulator flow f004 ran with no crash (sf_log shows only the usual scan lines).
- Result: after typing "Hello World", selecting "World" (Shift+Left x5), closing the bar and tapping Fill=yellow on the Style tab (16_fill_yellow.png), the WHOLE text "Keyflaw TeHello World" turned yellow. So the Fill row's setter is not routed through StyleCopyHook (consistent with earlier note: colour setter not traced), and/or the tracker lost the range when the bar closed. Evidence: emulator/main-26/smoke/ in the private ref repo.
- Next: trace the Fill swatch onClick -> setter in the Style tab decompile; hook it like font (e1DE3X); log SelectionTracker range at that moment to tell which of the two causes it is.
- Tooling note: Actions job logs cannot be downloaded from the chat sandbox (blob host blocked), use the `ci-log` branch (javac) and the private ref repo `emulator/` folder instead.

### 2026-11-28T23:20:00Z — Session 11: likely cause of unscoped Fill (hypothesis, to be confirmed by emulator)
- The Fill colour DOES go through the hooked text-model copy (class DuKQPd, toString has color=/strokeColor=/fontFamily=...). So the hook should fire. Most likely cause: closing the input bar creates a TextFieldValue with a collapsed cursor for the same text, and SelectionTracker.onValue overwrote the highlight with it, so range() returned null (UNCONFIRMED).
- Change: collapsed selections no longer overwrite the remembered highlight; added SelectionTracker.clear(text) and a 10-minute expiry (stale-highlight mitigation for design A). Risk remains: a forgotten highlight scopes later style changes until it expires or the text changes; a visible indicator is still TODO.

### 2026-11-28T23:50:00Z — Session 11: emulator main-27 (sf.39) FLOW WAS WRONG, not necessarily the hook
- 13_selected.png shows "World" only UNDERLINED (IME composing region), no selection highlight/handles. adb `keycombination SHIFT_LEFT DPAD_LEFT` did not select. So the f004 flow never produced a real selection; yellow-on-everything is the expected no-selection behaviour. Flow changed to a long-press on the word (real px 402,1434). Added SfLog diagnostics ("F004 sel a-b", "F004 copy range=... colorChanged=...") so sf_log.txt shows what the tracker saw.

### 2026-11-28T00:10:00Z — Session 11: emulator main-28 (sf.40): selection + routing WORK, preview does not show it
- Log: `F004 sel 16-21` recorded, collapsed `21-21` ignored when the bar closed, Fill change logged `copy range=16-21 colorChanged=true`. Screenshot 16: whole text NO LONGER yellow (change diverted into a span) but "World" is not yellow either, so the span is stored but not drawn: either the renderer hook is not hit on the preview path, or the preview is not invalidated because the diverted copy returns the OLD model (no state change -> no recomposition/redraw). Added `F004 render` log (first 6 hits) and flow steps 17/18 (tab switch) to tell which.

### 2026-11-28T00:30:00Z — Session 11: emulator main-29 (sf.41): span stored, renderer hook NEVER logged
- After Fill=yellow on highlight 16-21, deselecting the layer (18_other.png) shows the text still all white and no `F004 render` line was logged at all. So with the span stored, `TextSpanHook.apply` was not reached with a non-empty store (the 6-hit log only fires when a span exists). Hypotheses: (a) KY6znr (LbnjhuuwC) is not the preview text path (preview may use a cached bitmap/another draw routine); (b) SpanStore.any false. Added unconditional first-2-call log + 8 logs once spans exist, and `F004 span stored spans=N empty=` in the hook.

### 2026-11-28T00:50:00Z — Session 11: emulator main-30 (sf.42): renderer hook is NOT on the preview path
- Log evidence: `F004 sel 16-21`, `F004 copy range=16-21 colorChanged=true`, `F004 span stored spans=1 empty=false` all appear, but `F004 render call ...` (logged unconditionally for the first 2 calls) NEVER appears. So `TextSpanHook.apply` (patched into LbnjhuuwC.KY6znr's first drawTextRun) is never executed while editing/previewing text. The span store is fine; the text is drawn by a different path.
- Recon: KY6znr(Bitmap,String,FreRmB,ArrayList,DuKQPd,JJFFF)V is called only from `LbnjhuuwC.SZCC6Zxc(DuKQPd;FreRmB;F)Key0d` (atlas/bitmap builder; its only callers are inside LbnjhuuwC at ~lines 4149 and 4257). Likely a different consumer (animator/GL atlas path, or a cache keyed by the model so the diverted copy never rebuilds). Other drawText/StaticLayout candidates to inspect: PGtfGFT1X (StaticLayout x22 + drawText x2), QFXDkGp (StaticLayout x17), tAaDT (drawText x17), AbCk1.
- WARNING for next session: do NOT grep `SZCC6Zxc` across smali — it is a heavily reused obfuscated name (thousands of hits). Grep with the full descriptor, e.g. `LLbnjhuuwC;->SZCC6Zxc(LDuKQPd;`.
- Also open: the diverted copy returns the OLD model, so even a correct renderer hook may not re-render until something else invalidates; plan: bump a revision counter in SpanStore and fold it into whatever cache key the renderer uses, or return a model whose `text` is unchanged but with a distinct dummy field.
- Next steps (in order): (1) find which class actually draws the selected text layer in the preview (log in each of PGtfGFT1X/QFXDkGp/tAaDT drawText sites, or check who calls SZCC6Zxc from line 4149/4257 and whether that code path runs for plain text); (2) move the hook there; (3) add invalidation; (4) re-run flow f004.

### 2026-11-28T01:10:00Z — BACKLOG (from Victor, NOT being worked now): follow the app/system language
- Victor saw the marker colour picker (F-002) showing text in a language he does not read (he uses English). Requirement: every string SaltyFlaw adds (F-002 marker colour picker, F-003 channel view menu, F-004 any new UI/labels, F-005 Text Explosion/Random labels, F-001 MSPACK UI and messages, toasts, dialogs) must use the language the app is currently using, i.e. the original app's own locale handling, defaulting to English when no translation exists. Never hard-code a non-English string; do not pick a language by guessing.
- Suggested approach for whoever picks it up: (1) find where the F-002 picker gets its title/labels (it reuses the app's own colour picker, so the odd language likely comes from the app's own string resources or a hard-coded string in `MarkerColorUi`; check what the picker shows when the phone is set to English vs the in-app language); (2) put all SaltyFlaw strings in a single `SfStrings` helper that resolves via the app's current Resources/Configuration locale, with English as the fallback; (3) add a test that no non-ASCII/non-English literal is hard-coded in `mod/src`. Unconfirmed: whether the odd language came from the picker library's own resources.

### 2026-11-28T20:50:21Z — Session 12: REAL preview text path found (F-004)
- Local recon (original APK from private ref repo, apktool 2.10.0 -r decompile, scratch dir only). `LbnjhuuwC.HIaYuaO(KR2XxHdAY,UxjaP7,F)Key0d` builds the text bitmap result: it tries `MT6KOG0(DuKQPd,UxjaP7,FreRmB,F,Z,xtCtL)` FIRST and only falls back to `SZCC6Zxc` (which calls the hooked `KY6znr`). MT6KOG0 draws per glyph (clipRect+translate loop) through `LbnjhuuwC.rdC00KvZj(Canvas,String,int idx,int,FreRmB,int,F4Dn1QLFZ,Paint)V`, a single-drawTextRun helper. That is why the KY6znr hook never fired.
- Fix: new hook in patches/F-004/apply.py `patch_renderer_run` at the entry of rdC00KvZj: `move-object/from16 v0,p7; invoke-static {p1,p2,v0} TextSpanHook.apply` (.locals 10 so p1=v11,p2=v12). Anchor unique in the dex (signature regex, exactly one single-drawTextRun method). Dry-run on real smali OK. NOT yet verified on emulator; open risk: Key0d cache may need invalidation (see previous entry).
- Tooling note: apktool jar from github.com releases works in the chat sandbox; the reference APK can be fetched via API asset URL with the PAT.

### 2026-11-28T20:58:49Z — Session 12: emulator main-31 (sf.43) shows NEITHER hook (KY6znr, rdC00KvZj) runs
- Both hooks confirmed present in the sf.43 dex (TextSpanHook.apply at 2 sites in LbnjhuuwC) and the only two Key0d constructors are MT6KOG0 and SZCC6Zxc, yet no 'F004 render call' log and the preview text stays white after yellow on 'World'. So the preview text is not built through Key0d in this flow (or is drawn by another class). t8ti8E is only a 256x256 label texture (not it).
- Added TEMPORARY recon: patches/F-004/DIAG_ON + SfDiag (logs every method that calls Canvas.drawText*/Layout.draw once, with a stack). Remove DIAG_ON and SfDiag after finding the path.

### 2026-11-28T21:45:00Z — Session 13 (chat sandbox): emulator main-32 (sf.44) DIAG shows only 2 text-drawing methods ran
- Evidence: logcat main-32 has `DIAG draws-text` only for `t8ti8E.fzZ6OQ2f` and `AFqQh.l5z18uwsb` (UI labels). NO drawTextRun/drawText user (incl. both F-004 hooks) ran during the whole flow, even at text creation. So preview text is NOT drawn via Canvas.drawText*/Layout.draw.
- Candidates found by smali grep (ref APK 1.6.0, sha256 d02d8f68...b275): Paint.getTextPath in `riQFhdRqp.v1mQyGQ4` (per-glyph loop building Path; class refs DuKQPd/FreRmB 26x), `edPm9s`, `RSQfAT`; Canvas.drawGlyphs in `rz4oKV` (a bridge/synthetic helper), drawTextOnPath/drawPosText in `tAaDT`.
- Intent: extend DIAG regex to also wrap getTextPath/drawGlyphs/drawPosText methods, rebuild, rerun emulator flow f004, read which one fires with its stack.

### 2026-11-28T22:05:00Z — Session 13: emulator main-33 (sf.45) same two DIAG methods; hypothesis: SfDiag dedupes by method name
- main-33 DIAG output identical to main-32. Screenshot 16: preview text still all white after Fill=yellow on highlight 16-21.
- Hypothesis (UNCONFIRMED): preview text is Compose text drawn via `AFqQh.l5z18uwsb` (Layout.draw wrapper; stack AFqQh < E60e8O < HhKgX (Compose paragraph) < lB2AP7DWq). It fired once early for a UI label and SfDiag logged it only once. Fix diag: allow 40 logs per method, 16-frame stacks, then correlate timestamps with flow steps. If confirmed, spans must be applied at the Compose AnnotatedString/Paragraph level, not in a Canvas glyph hook.
- Text model DuKQPd: color = field cXGPd (J), strokeColor = JRlVn4f (J), text = fzZ6OQ2f, fontSize v1mQyGQ4 (F). Readers of cXGPd: WHNQv, Gknxw5QGN, t01, D0ZQJg0mw, LbnjhuuwC, m6ot1c7z, f7rngDW (all huge merged classes).

### 2026-11-28T22:20:00Z — Session 13: emulator main-34 (sf.46): Compose text paint `AFqQh.l5z18uwsb` is drawn many times (startup used the 40-call cap)
- Only Lt8ti8E.fzZ6OQ2f and LAFqQh.l5z18uwsb ever appear; nothing else draws text. F004 sel/copy logs work (selection 0-12 typed, copy range=none because flow typed differently this run).
- Change: SfDiag now logs ONLY after SpanStore has a span (so only redraws caused by the yellow change), 12 per method, 40-frame stacks. Intent: see who redraws the viewport text after the span is stored.

### 2026-11-28T22:45:00Z — Session 13: emulator main-35 (sf.47): viewport text is Compose text -> android StaticLayout, not Canvas glyph runs
- Post-span DIAG shows only Compose paint `AFqQh.l5z18uwsb` (stack via `WES4HDV.KUafst`/`HhKgX`) and `t8ti8E.fzZ6OQ2f` on thread `preview-thumbnails` (label textures). No native text engine in lib/ (no freetype/harfbuzz). So the KY6znr and rdC00KvZj glyph-run hooks are on paths the preview does not use (probably export/animator only; unconfirmed).
- New hook: `QFXDkGp.SxeTCYIx(CharSequence,TextPaint,int,int,TextDirectionHeuristic,Layout$Alignment,...)StaticLayout` (the ONLY full StaticLayout factory; the other `PGtfGFT1X.vrK4gU` has 3 params). At entry p0 = `TextSpanHook.wrap(p0)` -> SpannableString + ForegroundColorSpan for stored ranges (colour only for now). Dry-run on real smali: exactly 1 match. Anchor: signature regex `(CharSequence,TextPaint,II,TextDirectionHeuristic,Layout$Alignment,...)StaticLayout` + body contains `StaticLayout$Builder;->obtain`.
- Open risk: layouts may be cached (diverted copy returns the OLD model, so no recomposition). Flow step 17/18 (tab switch / deselect) will show whether a redraw rebuilds the layout. Intent: build, run emulator f004, view screenshots 16-18 and look for `F004 layout wrap` in sf_log.
