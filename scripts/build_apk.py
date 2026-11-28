#!/usr/bin/env python3
"""Compile mod/src Java code to dex, merge into smali_classes5, build universal & per-ABI APKs, zipalign and sign."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import zipfile
from pathlib import Path


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def repack_apk(universal_apk: Path, keep_abi: str | None, out_apk: Path) -> None:
    """Copy APK entries with AndroidManifest.xml and resources.arsc first and no data-descriptor flags."""
    priority = {"AndroidManifest.xml": 0, "resources.arsc": 1}
    with zipfile.ZipFile(universal_apk, "r") as zin, zipfile.ZipFile(out_apk, "w") as zout:
        entries = [
            info for info in zin.infolist()
            if not (keep_abi and info.filename.startswith("lib/") and not info.filename.startswith(f"lib/{keep_abi}/"))
        ]
        entries.sort(key=lambda i: (priority.get(i.filename, 2), i.filename))
        for info in entries:
            data = zin.read(info.filename)
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zout.writestr(zi, data)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", required=True, type=Path)
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--apktool-jar", required=True, type=Path)
    parser.add_argument("--android-jar", required=True, type=Path)
    parser.add_argument("--d8-bin", required=True, type=Path)
    parser.add_argument("--zipalign-bin", required=True, type=Path)
    parser.add_argument("--apksigner-bin", required=True, type=Path)
    parser.add_argument("--version-name", required=True)
    parser.add_argument("--keystore", required=True, type=Path)
    parser.add_argument("--store-pass", required=True)
    parser.add_argument("--key-alias", required=True)
    parser.add_argument("--key-pass", required=True)
    args = parser.parse_args()

    tmp_build = args.out_dir / "_build_tmp"
    if tmp_build.exists():
        shutil.rmtree(tmp_build)
    tmp_build.mkdir(parents=True, exist_ok=True)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    mod_src = args.repo_root / "mod" / "src"
    java_files = [str(p) for p in sorted(mod_src.rglob("*.java"))]
    if not java_files:
        raise RuntimeError(f"No Java sources found in {mod_src}")

    classes_dir = tmp_build / "classes"
    classes_dir.mkdir()
    run([
        "javac", "--release", "11",
        "-cp", str(args.android_jar),
        "-d", str(classes_dir),
        *java_files,
    ])

    class_files = [str(p) for p in sorted(classes_dir.rglob("*.class"))]
    dex_dir = tmp_build / "dex"
    dex_dir.mkdir()
    run([
        str(args.d8_bin),
        "--min-api", "26",
        "--lib", str(args.android_jar),
        "--output", str(dex_dir),
        *class_files,
    ])

    mod_dex = dex_dir / "classes.dex"
    if not mod_dex.exists():
        raise RuntimeError("d8 did not produce classes.dex")

    # Find next available smali_classesN index
    n = 2
    while (args.work_dir / f"smali_classes{n}").exists():
        n += 1
    smali_out = args.work_dir / f"smali_classes{n}"
    helper_dir = tmp_build / "helper"
    helper_dir.mkdir()
    helper_java = helper_dir / "DexToSmali.java"
    helper_java.write_text(
        """import com.android.tools.smali.baksmali.Baksmali;
import com.android.tools.smali.baksmali.BaksmaliOptions;
import com.android.tools.smali.dexlib2.DexFileFactory;
import com.android.tools.smali.dexlib2.dexbacked.DexBackedDexFile;
import com.android.tools.smali.dexlib2.iface.MultiDexContainer;
import java.io.File;

public final class DexToSmali {
    public static void main(String[] args) throws Exception {
        File dexFile = new File(args[0]);
        File outDir = new File(args[1]);
        MultiDexContainer container =
                DexFileFactory.loadDexContainer(dexFile, null);
        BaksmaliOptions opts = new BaksmaliOptions();
        for (Object nameObj : container.getDexEntryNames()) {
            DexBackedDexFile df = container.getEntry((String) nameObj).getDexFile();
            Baksmali.disassembleDexFile(df, outDir, 2, opts);
        }
    }
}
""",
        encoding="utf-8",
    )
    run(["javac", "--release", "11", "-cp", str(args.apktool_jar), "-d", str(helper_dir), str(helper_java)])
    run([
        "java", "-cp", f"{helper_dir}:{args.apktool_jar}",
        "DexToSmali", str(mod_dex), str(smali_out),
    ])

    unsigned_univ = tmp_build / "universal-unsigned.apk"
    run([
        "java", "-Xmx3g", "-jar", str(args.apktool_jar),
        "b", str(args.work_dir), "-o", str(unsigned_univ),
    ])

    # Determine ABIs present in lib/
    lib_dir = args.work_dir / "lib"
    abis = sorted([p.name for p in lib_dir.iterdir() if p.is_dir()]) if lib_dir.exists() else []

    univ_norm = tmp_build / "universal-norm-unsigned.apk"
    repack_apk(unsigned_univ, None, univ_norm)
    targets = [("universal", univ_norm)]
    for abi in abis:
        abi_unsigned = tmp_build / f"{abi}-unsigned.apk"
        repack_apk(unsigned_univ, abi, abi_unsigned)
        targets.append((abi, abi_unsigned))

    for label, src_apk in targets:
        aligned = tmp_build / f"{label}-aligned.apk"
        signed = args.out_dir / f"saltyflaw-v{args.version_name}-{label}.apk"
        run([str(args.zipalign_bin), "-p", "-f", "4", str(src_apk), str(aligned)])
        run([
            str(args.apksigner_bin), "sign",
            "--ks", str(args.keystore),
            "--ks-pass", f"pass:{args.store_pass}",
            "--ks-key-alias", args.key_alias,
            "--key-pass", f"pass:{args.key_pass}",
            "--out", str(signed),
            str(aligned),
        ])
        print(f"Built signed APK: {signed} ({signed.stat().st_size} bytes)")

    shutil.rmtree(tmp_build)


if __name__ == "__main__":
    main()
