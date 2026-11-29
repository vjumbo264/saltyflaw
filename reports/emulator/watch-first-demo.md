# F-000B watch loop demo (2026-11-29)
- Branch wip-dev, flow smoke, commit 95e3e2d: build 37 s, flow incl. 6 channel-view checks, commit-to-screenshot 208 s, 0 fatal exceptions.
- Results (screenshots, XML, recording, logcat) are pushed to branch `wip-results` of the private reference repo (they show the original app UI).
- Bugs fixed on the way: backgrounded `adb shell screenrecord` swallowed stdin and hung the flow; publish step lacked a git identity.
