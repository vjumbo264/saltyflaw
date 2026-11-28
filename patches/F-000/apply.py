#!/usr/bin/env python3
"""F-000: Foundation, baseline branding, manifest isolation, and gate neutralization."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

NEW_PKG = "com.motionsalt.saltyflaw"
OLD_PKG = "com.ryn.keyflaw"


class AnchorError(RuntimeError):
    def __init__(self, anchor: str, message: str) -> None:
        super().__init__(f"[F-000] Anchor '{anchor}' failed: {message}")
        self.anchor = anchor


def patch_manifest(work_dir: Path) -> None:
    manifest_path = work_dir / "AndroidManifest.xml"
    if not manifest_path.exists():
        raise AnchorError("F000_MANIFEST", "AndroidManifest.xml missing")
    text = manifest_path.read_text(encoding="utf-8")
    if f'package="{OLD_PKG}"' not in text:
        raise AnchorError("F000_MANIFEST_PACKAGE", f'Expected package="{OLD_PKG}" in AndroidManifest.xml')

    text = text.replace(f'package="{OLD_PKG}"', f'package="{NEW_PKG}"')
    # Remove sharedUserId if present so side-by-side install never conflicts
    text = re.sub(r'\s+android:sharedUserId="[^"]*"', "", text)

    # Rename authorities, dynamic receiver permission, and any manifest references
    # EXCEPT android:name="com.ryn.keyflaw.MainActivity" (and any com.ryn.keyflaw.* class names)
    replacements = [
        (f'android:authorities="{OLD_PKG}.', f'android:authorities="{NEW_PKG}.'),
        (f'android:name="{OLD_PKG}.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"',
         f'android:name="{NEW_PKG}.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"'),
    ]
    for old, new in replacements:
        if old not in text:
            raise AnchorError("F000_MANIFEST_AUTHORITIES", f"Missing manifest attribute prefix: {old}")
        text = text.replace(old, new)

    manifest_path.write_text(text, encoding="utf-8")


def patch_apktool_yml(work_dir: Path, version_name: str, version_code: int) -> None:
    yml_path = work_dir / "apktool.yml"
    if not yml_path.exists():
        raise AnchorError("F000_APKTOOL_YML", "apktool.yml missing")
    text = yml_path.read_text(encoding="utf-8")
    new_text, n1 = re.subn(r"(^\s*versionCode:\s*).*$", rf"\g<1>{version_code}", text, flags=re.MULTILINE)
    new_text, n2 = re.subn(r"(^\s*versionName:\s*).*$", rf"\g<1>{version_name}", new_text, flags=re.MULTILINE)
    if n1 != 1 or n2 != 1:
        raise AnchorError("F000_APKTOOL_YML", f"Failed to update versionCode/versionName (n1={n1}, n2={n2})")
    yml_path.write_text(new_text, encoding="utf-8")


def patch_strings_and_paths(work_dir: Path, app_name: str) -> None:
    strings_path = work_dir / "res" / "values" / "strings.xml"
    if not strings_path.exists():
        raise AnchorError("F000_STRINGS_XML", "res/values/strings.xml missing")
    text = strings_path.read_text(encoding="utf-8")
    new_text, count = re.subn(
        r'(<string\s+name="app_name">)[^<]*(</string>)',
        rf"\g<1>{app_name}\g<2>",
        text,
    )
    if count != 1:
        raise AnchorError("F000_APP_NAME_STRING", f"Expected 1 app_name string, found {count}")
    strings_path.write_text(new_text, encoding="utf-8")

    file_paths = work_dir / "res" / "xml" / "file_paths.xml"
    if file_paths.exists():
        fp_text = file_paths.read_text(encoding="utf-8")
        fp_text = fp_text.replace("Documents/Keyflaw/", f"Documents/{app_name}/")
        file_paths.write_text(fp_text, encoding="utf-8")


def patch_icons(work_dir: Path, patch_res_dir: Path) -> None:
    res_dir = work_dir / "res"
    if not res_dir.exists():
        raise AnchorError("F000_RES_DIR", "res/ missing")

    # Delete original launcher icon resources that conflict with generated PNG/drawable assets
    to_remove = [
        res_dir / "drawable" / "$ic_launcher_background__0.xml",
        res_dir / "drawable" / "ic_launcher_background.xml",
        res_dir / "drawable" / "ic_launcher_foreground.xml",
    ]
    for p in res_dir.glob("mipmap-*/ic_launcher*.webp"):
        to_remove.append(p)
    for p in res_dir.glob("mipmap-*/ic_launcher*.png"):
        to_remove.append(p)
    for p in res_dir.glob("mipmap-anydpi*/ic_launcher*.xml"):
        to_remove.append(p)
    for p in to_remove:
        if p.exists():
            p.unlink()

    public_xml = res_dir / "values" / "public.xml"
    if public_xml.exists():
        pub_text = public_xml.read_text(encoding="utf-8")
        pub_text = re.sub(
            r'\s*<public\s+type="drawable"\s+name="\$ic_launcher_background__0"[^>]*/>\n?',
            "\n",
            pub_text,
        )
        public_xml.write_text(pub_text, encoding="utf-8")

    for src in patch_res_dir.rglob("*"):
        if src.is_file():
            rel = src.relative_to(patch_res_dir)
            dst = res_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def find_smali_files(work_dir: Path) -> list[Path]:
    files: list[Path] = []
    for d in sorted(work_dir.glob("smali*")):
        if d.is_dir():
            files.extend(sorted(d.rglob("*.smali")))
    return files


def patch_fileprovider_authority(smali_files: list[Path]) -> None:
    # Anchor: method calling FileProvider with "com.ryn.keyflaw" + ".fileprovider"
    matched = 0
    for f in smali_files:
        txt = f.read_text(encoding="utf-8")
        if f'const-string v0, "{OLD_PKG}"' in txt and 'const-string v1, ".fileprovider"' in txt:
            txt2 = txt.replace(f'const-string v0, "{OLD_PKG}"', f'const-string v0, "{NEW_PKG}"')
            txt2 = txt2.replace(f"Android/data/{OLD_PKG}/", f"Android/data/{NEW_PKG}/")
            f.write_text(txt2, encoding="utf-8")
            matched += 1
    if matched == 0:
        raise AnchorError(
            "F000_FILEPROVIDER_AUTHORITY",
            f'Could not find smali method with "{OLD_PKG}" + ".fileprovider"',
        )


def patch_version_constants(work_dir: Path, version_name: str, version_code: int) -> None:
    main_act = work_dir / "smali_classes2" / "com" / "ryn" / "keyflaw" / "MainActivity.smali"
    if not main_act.exists():
        candidates = list(work_dir.glob("smali*/com/ryn/keyflaw/MainActivity.smali"))
        if not candidates:
            raise AnchorError("F000_MAIN_ACTIVITY", "MainActivity.smali not found")
        main_act = candidates[0]

    txt = main_act.read_text(encoding="utf-8")
    pattern = re.compile(
        r'(const-string v0, )"[^"]*"((?:\s+|\.line \d+)*sput-object v0, L([^;]+);->[^:]+:Ljava/lang/String;(?:\s+|\.line \d+)*)'
        r'(?:const/16|const) v0, 0x[0-9a-fA-F]+((?:\s+|\.line \d+)*sput v0, L\3;->[^:]+:I(?:\s+|\.line \d+)*const-string v0, "\d{4}-\d{2}-\d{2}")'
    )
    m = pattern.search(txt)
    if not m:
        raise AnchorError(
            "F000_VERSION_CONSTANTS",
            "Could not find versionName/versionCode/buildDate triad in MainActivity.onCreate",
        )
    replacement = f'\\g<1>"{version_name}"\\g<2>const v0, {hex(version_code)}\\g<4>'
    new_txt = txt[:m.start()] + pattern.sub(replacement, m.group(0), count=1) + txt[m.end():]
    main_act.write_text(new_txt, encoding="utf-8")


def patch_about_banner(smali_files: list[Path]) -> None:
    # Anchor: method containing " (build ", "Device: ", and const-string v1, "Keyflaw"
    matched = 0
    method_pat = re.compile(
        r"(\.method [^\n]*\(Landroid/content/Context;Z\)Ljava/lang/String;[\s\S]*?\.end method)"
    )
    for f in smali_files:
        txt = f.read_text(encoding="utf-8")
        if 'const-string p1, " (build "' in txt and 'const-string v6, "Device: "' in txt:
            def repl(m):
                body = m.group(1)
                if 'const-string p1, " (build "' in body and 'const-string v1, "Keyflaw"' in body:
                    hook = (
                        "invoke-static {p0}, Lcom/motionsalt/saltyflaw/SaltyFlawBranding;->getAboutDisplayLabel(Landroid/content/Context;)Ljava/lang/String;\n\n"
                        "    move-result-object v1"
                    )
                    return body.replace('const-string v1, "Keyflaw"', hook)
                return body
            txt2, n = method_pat.subn(repl, txt)
            if txt2 != txt:
                f.write_text(txt2, encoding="utf-8")
                matched += 1
    if matched == 0:
        raise AnchorError(
            "F000_ABOUT_BANNER",
            'Could not find version/device About formatter containing " (build " and "Device: "',
        )


def patch_about_version_row(smali_files: list[Path]) -> None:
    # Anchor: Settings/About composable calling c4yZs8Hyy() + Lpg0 version fields + s0Vm9dE(ILjava/lang/String;)
    pat = re.compile(
        r'(c4yZs8Hyy\(\)Ljava/lang/String;[\s\S]{0,400}?'
        r's0Vm9dE\(ILjava/lang/String;\)Ljava/lang/String;\s+'
        r'move-result-object (v\d+|p\d+))'
    )
    matched = 0
    for f in smali_files:
        t = f.read_text(encoding="utf-8")
        if "c4yZs8Hyy()" in t and "s0Vm9dE(ILjava/lang/String;)" in t:
            def repl(m):
                reg = m.group(2)
                return (
                    m.group(1)
                    + f"\n\n    invoke-static {{{reg}}}, Lcom/motionsalt/saltyflaw/SaltyFlawBranding;->appendAboutCredit(Ljava/lang/String;)Ljava/lang/String;\n\n"
                    + f"    move-result-object {reg}"
                )
            t2, n = pat.subn(repl, t, count=1)
            if n > 0:
                f.write_text(t2, encoding="utf-8")
                matched += n
    if matched == 0:
        raise AnchorError(
            "F000_ABOUT_VERSION_ROW",
            "Could not find Settings/About version row calling c4yZs8Hyy() and s0Vm9dE()",
        )


def patch_gate_manager(work_dir: Path) -> None:
    candidates = list(work_dir.glob("smali*/com/ryn/keyflaw/firebase/KeyflawGateManager.smali"))
    if not candidates:
        raise AnchorError("F000_GATE_MANAGER", "KeyflawGateManager.smali not found")
    gate_file = candidates[0]
    txt = gate_file.read_text(encoding="utf-8")

    sig = ".method public static evaluateGate(Landroid/app/Activity;Lcom/ryn/keyflaw/firebase/AppRemoteConfig;Ljava/lang/Runnable;)V"
    idx = txt.find(sig)
    if idx == -1:
        raise AnchorError("F000_GATE_EVALUATE_METHOD", "evaluateGate signature not found")
    end_idx = txt.find(".end method", idx)
    if end_idx == -1:
        raise AnchorError("F000_GATE_EVALUATE_END", "evaluateGate .end method not found")

    new_method = f"""{sig}
    .locals 1

    if-eqz p0, :cond_salty_done

    invoke-virtual {{p0}}, Landroid/app/Activity;->isFinishing()Z

    move-result v0

    if-eqz v0, :cond_salty_pass

    goto :goto_salty_done

    :cond_salty_pass
    invoke-static {{p0}}, Lcom/ryn/keyflaw/firebase/KeyflawGateManager;->removeBlockingScreen(Landroid/app/Activity;)V

    const/4 v0, 0x1

    sput-boolean v0, Lcom/ryn/keyflaw/firebase/KeyflawGateManager;->sHasPassedInitialGate:Z

    if-eqz p2, :cond_salty_done

    invoke-interface {{p2}}, Ljava/lang/Runnable;->run()V

    :cond_salty_done
    :goto_salty_done
    return-void
.end method"""

    txt2 = txt[:idx] + new_method + txt[end_idx + len(".end method"):]
    gate_file.write_text(txt2, encoding="utf-8")


def patch_suite_scan_dirs(work_dir: Path, app_name: str) -> None:
    candidates = list(work_dir.glob("smali*/com/ryn/keyflaw/effects/loader/SuiteManager.smali"))
    if not candidates:
        raise AnchorError("F000_SUITE_MANAGER", "SuiteManager.smali not found")
    sm = candidates[0]
    txt = sm.read_text(encoding="utf-8")
    anchor = (
        f'    const-string v2, "/storage/emulated/0/Android/media/{OLD_PKG}"\n\n'
        f'    invoke-virtual {{v1, v2}}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z'
    )
    # Match with flexible blank lines
    pat = re.compile(
        rf'([ \t]*const-string v2, "/storage/emulated/0/Android/media/{re.escape(OLD_PKG)}"\s+'
        r'invoke-virtual \{v1, v2\}, Ljava/util/ArrayList;->add\(Ljava/lang/Object;\)Z)'
    )
    m = pat.search(txt)
    if not m:
        raise AnchorError("F000_SUITE_SCAN_DIRS", "SuiteManager media scan directory anchor not found")
    extra = (
        f'\n\n    const-string v2, "/storage/emulated/0/Documents/{app_name}/Effects"\n\n'
        f'    invoke-virtual {{v1, v2}}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n\n'
        f'    const-string v2, "/storage/emulated/0/Documents/{app_name}"\n\n'
        f'    invoke-virtual {{v1, v2}}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n\n'
        f'    const-string v2, "/storage/emulated/0/Android/media/{NEW_PKG}"\n\n'
        f'    invoke-virtual {{v1, v2}}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z'
    )
    sm.write_text(txt[:m.end()] + extra + txt[m.end():], encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", required=True, type=Path)
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--version-name", required=True)
    parser.add_argument("--version-code", required=True, type=int)
    args = parser.parse_args()

    app_name_file = args.repo_root / "branding" / "app_name.txt"
    if not app_name_file.exists():
        raise AnchorError("F000_APP_NAME_FILE", "branding/app_name.txt missing")
    app_name = app_name_file.read_text(encoding="utf-8").strip()
    if not app_name:
        raise AnchorError("F000_APP_NAME_FILE", "branding/app_name.txt is empty")

    patch_manifest(args.work_dir)
    patch_apktool_yml(args.work_dir, args.version_name, args.version_code)
    patch_strings_and_paths(args.work_dir, app_name)
    patch_icons(args.work_dir, args.repo_root / "patches" / "F-000" / "res")

    smali_files = find_smali_files(args.work_dir)
    patch_fileprovider_authority(smali_files)
    patch_version_constants(args.work_dir, args.version_name, args.version_code)
    patch_about_banner(smali_files)
    patch_about_version_row(smali_files)
    patch_gate_manager(args.work_dir)
    patch_suite_scan_dirs(args.work_dir, app_name)

    print(json.dumps({
        "feature": "F-000",
        "status": "applied_cleanly",
        "notes": f"Applied branding ({app_name}, {NEW_PKG}, v{args.version_name} build {args.version_code}), icons, FileProvider authority, and gate neutralization."
    }))


if __name__ == "__main__":
    main()
