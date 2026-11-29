# Testing on GitHub Actions (F-000B)

**Chosen option: A.** x86_64 `ubuntu-latest` runner with KVM enabled by a udev rule, Android 11 (API 30) `google_apis` x86_64 image
(its built-in ARM translation runs KeyFlaw, which ships only arm64-v8a and armeabi-v7a native libs), software GL (`swiftshader_indirect`).
Probes: see `docs/FINDINGS.md` (session 4 entry "EMULATOR WORKS") and `.github/workflows/probe-runners.yml`.
Limits: shader output may differ slightly from a phone, video decode and timings are not representative; check visuals numerically.

## Single run (slow, full)
Push a branch `emu/<name>` (or run `emulator-test.yml` manually). It downloads the newest successful `build.yml` artifact, runs
`tests/flows/$(cat tests/flows/ACTIVE)/run.sh <apk> <outdir>`, and pushes screenshots, uiautomator XML and logcat to the PRIVATE repo
`vjumbo264/saltyflaw-reference` under `emulator/<branch>-<run>/smoke/`. A summary is committed to `reports/emulator/<run>.md` in the main repo.
Screenshots stay private because they show the original app's UI.

## Fast loop (watch mode)
Run `watch.yml` (Actions > Watch > Run workflow, branch `wip-dev`). It decompiles the base APK once (cached), boots the emulator once, then every ~25 s
checks `origin/wip`. On a new commit it copies the pristine decompile, applies patches, builds a debug-signed APK, runs the flow named in
`tests/watch/current-flow.txt`, and pushes `watch/latest/` (report.md, screenshots, XML, recording.mp4, sf_log.txt) to branch
`wip-results` of the PRIVATE reference repo. Read it with the PAT through the GitHub contents API. It exits after 30 min without a new commit.
It only runs this repo's scripts on `wip-dev` commits; it is not a remote shell and creates no releases or tags.

## Add a flow
Create `tests/flows/<id>/run.sh` (args: apk, outdir; install with `adb install -r -g`, drive with `adb shell input`, `tap_text` helper in `smoke/run.sh`,
write `steps.txt`, take screenshots with `shot`). Set `tests/watch/current-flow.txt` (watch) or `tests/flows/ACTIVE` (emu runs).
