# Findings (append-only)
- Session 1: PAT verified: can read vjumbo264/saltyflaw (public, default branch main) and vjumbo264/saltyflaw-reference (private, main).
- Session 1: KEYFLAW_APK_LINK (cf.linkulu.com) is NOT reachable from the Claude chat sandbox (egress allowlist only permits github, npm, pypi etc.). curl returned HTTP 000. Needs a GitHub-hosted download path (see next_steps).
- Session 1: The two icon reference images were NOT attached to the session; branding/source/ is empty.
- Session 1: The chat sandbox cannot run apktool/emulator at scale or persist across turns; real build work must run in GitHub Actions.
