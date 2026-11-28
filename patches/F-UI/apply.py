#!/usr/bin/env python3
"""F-UI: view-level hook that makes F-002 (long-press Mark) and F-003 (channel view) reachable.

Emulator evidence (docs/FINDINGS.md 2026-11-28T12:25) showed the earlier compose-level hooks were on the
wrong elements. This patch instead overrides Activity.dispatchTouchEvent in the app's MainActivity
(found via the AndroidManifest MAIN/LAUNCHER activity) and calls UiHooks.dispatch(activity, event);
UiHooks finds the real buttons through their accessibility labels. Anchors: manifest launcher activity,
its .super class, UiHooks (own code).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

FID = "F-UI"
UI = "Lcom/motionsalt/saltyflaw/UiHooks;"


class AnchorError(RuntimeError):
    def __init__(self, anchor: str, message: str) -> None:
        super().__init__(f"[{FID}] Anchor '{anchor}' failed: {message}")


def launcher_class(work: Path) -> str:
    m = (work / "AndroidManifest.xml").read_text(encoding="utf-8")
    for a in re.finditer(r"<activity\b[^>]*?android:name=\"([^\"]+)\"[^>]*?>.*?</activity>", m, re.S):
        if "android.intent.category.LAUNCHER" in a.group(0):
            return a.group(1)
    raise AnchorError("FUI_LAUNCHER_ACTIVITY", "no LAUNCHER activity in AndroidManifest.xml")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True, type=Path)
    ap.add_argument("--repo-root", required=True, type=Path)
    ap.add_argument("--version-name", default="")
    ap.add_argument("--version-code", default="")
    a = ap.parse_args()
    work = a.work_dir
    cls = launcher_class(work).lstrip(".")
    rel = cls.replace(".", "/") + ".smali"
    f = next((d / rel for d in sorted(work.glob("smali*")) if (d / rel).exists()), None)
    if f is None:
        raise AnchorError("FUI_ACTIVITY_SMALI", f"{rel} not found")
    t = f.read_text(encoding="utf-8")
    if "UiHooks" in t:
        raise AnchorError("FUI_ALREADY_PATCHED", f"{f.name} already patched")
    sup = re.search(r"^\.super (L[\w$/]+;)", t, re.M).group(1)
    me = re.search(r"^\.class [^\n]*? (L[\w$/]+;)", t, re.M).group(1)
    m = re.search(r"^\.method public (?:final )?dispatchTouchEvent\(Landroid/view/MotionEvent;\)Z\n(.*?)^\.end method", t, re.M | re.S)
    if m:
        body = m.group(0)
        loc = re.search(r"\.locals (\d+)", body)
        if not loc or int(loc.group(1)) < 1:
            raise AnchorError("FUI_EXISTING_LOCALS", "existing dispatchTouchEvent has no spare local register")
        v0 = "v0"
        ins = (f"    invoke-static {{p0, p1}}, {UI}->dispatch(Landroid/app/Activity;Landroid/view/MotionEvent;)Z\n\n"
               f"    move-result {v0}\n\n    if-eqz {v0}, :sf_go\n\n    const/4 {v0}, 0x1\n\n    return {v0}\n\n    :sf_go\n\n")
        new = re.sub(r"(\.locals \d+\n)", lambda mm: mm.group(1) + "\n" + ins, body, count=1)
        t = t.replace(body, new, 1)
        how = "prepended to existing dispatchTouchEvent"
    else:
        meth = f"""
.method public dispatchTouchEvent(Landroid/view/MotionEvent;)Z
    .locals 1

    invoke-static {{p0, p1}}, {UI}->dispatch(Landroid/app/Activity;Landroid/view/MotionEvent;)Z

    move-result v0

    if-eqz v0, :sf_go

    const/4 v0, 0x1

    return v0

    :sf_go
    invoke-super {{p0, p1}}, {sup}->dispatchTouchEvent(Landroid/view/MotionEvent;)Z

    move-result v0

    return v0
.end method
"""
        t = t.rstrip("\n") + "\n" + meth
        how = "added override"
    f.write_text(t, encoding="utf-8")
    print(json.dumps({"status": "applied_cleanly", "notes": f"{cls}: {how}"}))


if __name__ == "__main__":
    try:
        main()
    except AnchorError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
