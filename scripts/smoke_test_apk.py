#!/usr/bin/env python3
"""Verify built SaltyFlaw APKs: package id, version, certs, ABIs, icons, and mod DEX classes."""
from __future__ import annotations

import argparse
import re
import subprocess
import zipfile
from pathlib import Path


def run_out(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return proc.stdout + proc.stderr


def discover_mod_descriptors(repo_root: Path) -> list[str]:
    mod_src = repo_root / "mod" / "src"
    descriptors = []
    for p in sorted(mod_src.rglob("*.java")):
        rel = p.relative_to(mod_src).with_suffix("")
        descriptors.append("L" + rel.as_posix() + ";")
    return descriptors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apk-dir", required=True, type=Path)
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--aapt2-bin", required=True, type=Path)
    parser.add_argument("--apksigner-bin", required=True, type=Path)
    parser.add_argument("--zipalign-bin", type=Path, default=None)
    parser.add_argument("--expected-version-name", required=True)
    parser.add_argument("--expected-version-code", required=True, type=int)
    parser.add_argument("--expected-markers", nargs="*", default=[])
    args = parser.parse_args()

    app_name = (args.repo_root / "branding" / "app_name.txt").read_text(encoding="utf-8").strip()
    markers = sorted(set(discover_mod_descriptors(args.repo_root) + list(args.expected_markers)))
    apks = sorted(args.apk_dir.glob("*.apk"))
    if not apks:
        raise RuntimeError(f"No APKs found in {args.apk_dir}")

    cert_sha256s = set()
    for apk in apks:
        print(f"=== Smoke testing {apk.name} ===")
        if args.zipalign_bin is not None:
            run_out([str(args.zipalign_bin), "-c", "-p", "4", str(apk)])
        verify_out = run_out([str(args.apksigner_bin), "verify", "--print-certs", "-v", str(apk)])
        m_sha = re.search(r"Signer #1 certificate SHA-256 digest:\s*([0-9a-fA-F]+)", verify_out)
        if not m_sha:
            raise RuntimeError(f"Could not read signer SHA-256 for {apk.name}:\n{verify_out}")
        cert_sha256s.add(m_sha.group(1).lower())
        print("  Signer SHA-256:", m_sha.group(1).lower())

        badging = run_out([str(args.aapt2_bin), "dump", "badging", str(apk)])
        assert "name='com.motionsalt.saltyflaw'" in badging, f"Wrong package in {apk.name}"
        assert f"versionCode='{args.expected_version_code}'" in badging, f"Wrong versionCode in {apk.name}"
        assert f"versionName='{args.expected_version_name}'" in badging, f"Wrong versionName in {apk.name}"
        assert f"application-label:'{app_name}'" in badging, f"Wrong app_name in {apk.name}"

        with zipfile.ZipFile(apk, "r") as z:
            names = set(z.namelist())
            assert "res/mipmap-anydpi/ic_launcher.xml" in names, "Missing adaptive ic_launcher.xml"
            assert any(n.endswith("ic_launcher_monochrome.png") for n in names), "Missing monochrome icon"
            assert any(n.endswith("ic_launcher_foreground.png") for n in names), "Missing foreground icon"
            assert not any("ic_launcher" in n and n.endswith(".webp") for n in names), "Leftover .webp launcher icon!"

            so_files = [n for n in names if n.startswith("lib/") and n.endswith(".so")]
            if "-universal.apk" in apk.name:
                assert any(n.startswith("lib/arm64-v8a/") for n in so_files), "Universal missing arm64-v8a libs"
                assert any(n.startswith("lib/armeabi-v7a/") for n in so_files), "Universal missing armeabi-v7a libs"
            elif "-arm64-v8a.apk" in apk.name:
                assert so_files and all(n.startswith("lib/arm64-v8a/") for n in so_files), "arm64 APK ABI mismatch"
            elif "-armeabi-v7a.apk" in apk.name:
                assert so_files and all(n.startswith("lib/armeabi-v7a/") for n in so_files), "armeabi-v7a APK ABI mismatch"

            dex_blobs = [z.read(n) for n in names if n.startswith("classes") and n.endswith(".dex")]
            for marker in markers:
                mb = marker.encode("utf-8")
                if not any(mb in d for d in dex_blobs):
                    raise RuntimeError(f"Expected marker {marker} not found in DEX of {apk.name}")

    if len(cert_sha256s) != 1:
        raise RuntimeError(f"Inconsistent signer certs across APKs: {cert_sha256s}")
    print(f"All smoke tests passed cleanly ({len(apks)} APKs, {len(markers)} mod class markers verified)!")


if __name__ == "__main__":
    main()
