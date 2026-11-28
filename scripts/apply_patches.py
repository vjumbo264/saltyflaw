#!/usr/bin/env python3
"""Apply all feature patch sets in queue order and write REBASE_REPORT.md / rebase_report.json."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

FEATURE_ORDER = ["F-000", "F-002", "F-003", "F-UI", "F-004", "F-005", "F-001"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", required=True, type=Path)
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--version-name", required=True)
    parser.add_argument("--version-code", required=True, type=int)
    parser.add_argument("--version-label", default="original")
    parser.add_argument("--report-md", required=True, type=Path)
    parser.add_argument("--report-json", required=True, type=Path)
    parser.add_argument("--fail-on-broken", action="store_true")
    args = parser.parse_args()

    results = []
    any_broken = False
    f000_broken = False

    for fid in FEATURE_ORDER:
        patch_script = args.repo_root / "patches" / fid / "apply.py"
        if not patch_script.exists():
            continue
        cmd = [
            sys.executable,
            str(patch_script),
            "--work-dir", str(args.work_dir),
            "--repo-root", str(args.repo_root),
            "--version-name", args.version_name,
            "--version-code", str(args.version_code),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode == 0:
            parsed = None
            for line in reversed(proc.stdout.strip().splitlines()):
                line = line.strip()
                if line.startswith("{"):
                    try:
                        parsed = json.loads(line)
                        break
                    except json.JSONDecodeError:
                        pass
            results.append({
                "feature": fid,
                "status": parsed.get("status", "applied_cleanly") if parsed else "applied_cleanly",
                "notes": parsed.get("notes", "") if parsed else proc.stdout.strip(),
            })
        else:
            any_broken = True
            if fid == "F-000":
                f000_broken = True
            err_msg = (proc.stderr or proc.stdout).strip()
            results.append({
                "feature": fid,
                "status": "broken",
                "notes": err_msg,
            })

    report = {
        "version_label": args.version_label,
        "version_name": args.version_name,
        "version_code": args.version_code,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "f000_ok": not f000_broken,
        "any_broken": any_broken,
        "features": results,
    }
    args.report_json.parent.mkdir(parents=True, exist_ok=True)
    args.report_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# SaltyFlaw Rebase Report ({args.version_label})",
        "",
        f"- **Target SaltyFlaw version**: `{args.version_name}` (versionCode `{args.version_code}`)",
        f"- **Generated at**: `{report['generated_at']}`",
        f"- **Overall status**: `{'ALL CLEAN' if not any_broken else 'BROKEN ANCHORS DETECTED'}`",
        "",
        "| Feature | Status | Details |",
        "| --- | --- | --- |",
    ]
    for r in results:
        safe_notes = r["notes"].replace("\n", " ").replace("|", "\\|")
        lines.append(f"| `{r['feature']}` | `{r['status']}` | {safe_notes} |")
    lines.append("")

    args.report_md.parent.mkdir(parents=True, exist_ok=True)
    args.report_md.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))

    if args.fail_on_broken and any_broken:
        sys.exit(1)


if __name__ == "__main__":
    main()
