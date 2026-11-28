# Updating SaltyFlaw to a New KeyFlaw APK (Phone-Friendly Guide)

When KeyFlaw releases a new version and you have an APK download link, you can rebase SaltyFlaw entirely from your phone browser via GitHub Actions:

## Steps
1. Open the **`vjumbo264/saltyflaw`** repository on GitHub in your browser.
2. Tap **Actions** -> select **Rebase onto New KeyFlaw APK** (`rebase.yml`).
3. Tap **Run workflow**, fill in:
   - **`apk_url`**: Direct download link to the new KeyFlaw APK.
   - **`new_version_label`**: Short label for the new KeyFlaw version (for example `1.7.0`).
   - **`publish_release`**: Leave checked (`true`) to publish signed APKs automatically if all patches apply cleanly.
4. Wait for the workflow run to finish (usually ~3–5 minutes).

## What `rebase.yml` Does Automatically
- Downloads the new APK and archives it in the PRIVATE repo `vjumbo264/saltyflaw-reference` as a pre-release tagged `keyflaw-<label>` (the public repo never holds the original) so an expiring link won't lose it.
- Runs every feature patch (`F-000`, `F-002`, `F-003`, `F-004`, `F-005`, `F-001`) against the decompiled APK.
- Generates `docs/REBASE_REPORT.md`, posts the summary table directly in the workflow **Summary** page, and pushes the report to branch `rebase/<label>` (without breaking `main`).
- If **all features report `applied_cleanly`**: compiles `mod/src`, builds `universal`, `arm64-v8a`, and `armeabi-v7a` APKs, signs them with your persistent keystore, runs smoke checks, and publishes a new GitHub Release.
- If **any feature reports `broken`**: the Summary table and `docs/REBASE_REPORT.md` name the exact anchor ID (`Anchor '<ID>' failed`) so only that anchor pattern needs adjusting in `patches/<feature-id>/apply.py` (see `patches/ANCHORS.md`).
