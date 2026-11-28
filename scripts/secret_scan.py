#!/usr/bin/env python3
"""Fail the build if a tracked file looks like it contains a secret or third-party binary (public repo rule)."""
import re, subprocess, sys
PATTERNS = {
    "github token": re.compile(r"github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{30,}"),
    "private key": re.compile("-----BEGIN (?:RSA |EC |OPENSSH |)PRIVATE KEY-----"),
    "keystore password assignment": re.compile(r"(?i)(store|key)_?pass(word)?\s*[:=]\s*['\"][^'\"$]{4,}['\"]"),
}
BAD_EXT = (".apk", ".aab", ".dex", ".jks", ".keystore", ".so")
files = subprocess.check_output(["git", "ls-files"], text=True).split("\n")
bad = []
for f in filter(None, files):
    if f.lower().endswith(BAD_EXT):
        bad.append(f"{f}: forbidden file type in the public repo")
        continue
    try:
        text = open(f, encoding="utf-8", errors="ignore").read()
    except OSError:
        continue
    for name, pat in PATTERNS.items():
        if f != "scripts/secret_scan.py" and pat.search(text):
            bad.append(f"{f}: looks like {name}")
if bad:
    print("SECRET/THIRD-PARTY SCAN FAILED:\n" + "\n".join(bad)); sys.exit(1)
print(f"secret scan ok ({len(files)} files)")
