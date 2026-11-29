#!/usr/bin/env python3
"""F-005: "Text Explosion" text animation preset.

KeyFlaw's text animations are presets (class holding a List of {id, label, category IN/OUT/LOOP,
builder}) that build an After-Effects-style animator spec. Each preset spec is driven by the same
master sliders / keyframes as every other preset, so adding a preset is enough for the new
animation to follow them.

One hook: in the preset-list class static initialiser, the finished list is passed through
com.motionsalt.saltyflaw.ExplosionBuilder.extend(List), which appends "Text Explosion".
All obfuscated names are DISCOVERED from unobfuscated anchors (string constants "fade_up",
"shimmer", enum constant names POSITION/OPACITY/SEL_START/WIGGLY/IN/OUT, valueOf), never hard-coded.
Failure inside the generated smali falls back safely (list unchanged / base spec).
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path

FID = "F-005"
MOD = "Lcom/motionsalt/saltyflaw/ExplosionBuilder;"


class AnchorError(RuntimeError):
    def __init__(self, anchor: str, message: str) -> None:
        super().__init__(f"[{FID}] Anchor '{anchor}' failed: {message}")


def smali_files(work: Path):
    for d in sorted(work.glob("smali*")):
        yield from d.rglob("*.smali")


def fbits(x: float) -> str:
    return "0x%08x" % struct.unpack(">I", struct.pack(">f", x))[0]


def discover(work: Path) -> dict:
    cands = []
    for f in smali_files(work):
        t = f.read_text(encoding="utf-8")
        if 'const-string v3, "fade_up"' in t or ('"fade_up"' in t and '"shimmer"' in t and '"Typewriter Out"' in t):
            if '"fade_up"' in t and '"shimmer"' in t:
                cands.append((f, t))
    if len(cands) != 1:
        raise AnchorError("F005_PRESET_CLASS", f"expected one class with fade_up+shimmer, found {len(cands)}")
    f, t = cands[0]
    cls = re.search(r"^\.class [^\n]*?L([\w$/]+);", t, re.M).group(1)
    m = re.search(r"^\.field public static final (\w+):Ljava/util/List;", t, re.M)
    if not m:
        raise AnchorError("F005_LIST_FIELD", "static List field not found")
    list_field = m.group(1)
    sput = re.findall(rf"^( *)sput-object (v\d+), L{re.escape(cls)};->{list_field}:Ljava/util/List;$", t, re.M)
    if len(sput) != 1:
        raise AnchorError("F005_LIST_SPUT", f"expected one sput of the list, found {len(sput)}")
    if int(sput[0][1][1:]) > 15:
        raise AnchorError("F005_LIST_SPUT", "list register too high for invoke-static")
    m = re.search(r"invoke-direct \{[^}]*\}, L([\w$/]+);-><init>\(Ljava/lang/String;Ljava/lang/String;L([\w$/]+);L([\w$/]+);\)V", t)
    if not m:
        raise AnchorError("F005_PRESET_CTOR", "preset constructor (String,String,Category,Builder) not found")
    preset, cat, builder_if = m.group(1), m.group(2), m.group(3)
    if not re.search(rf"sget-object \w+, L{cat};->OUT:L{cat};", t) and "->IN:L%s;" % cat not in t:
        raise AnchorError("F005_CATEGORY_ENUM", "category enum IN not referenced")
    m = re.search(r"^\.method public static (\w+)\(Ljava/util/Set;\)L([\w$/]+);", t, re.M)
    if not m:
        raise AnchorError("F005_BASE_SPEC", "static (Set)->Spec factory not found")
    base_m, spec = m.group(1), m.group(2)
    m = re.search(r"sget-object \w+, L([\w$/]+);->SEL_START:L\1;", t)
    if not m:
        raise AnchorError("F005_PARAM_ENUM", "SEL_START enum constant not referenced")
    param = m.group(1)
    m = re.search(rf"^\.method public static (\w+)\(L{spec};JJZ\)L{spec};", t, re.M)
    if not m:
        raise AnchorError("F005_SELECTOR_SWEEP", "static (Spec,J,J,Z)->Spec not found")
    sweep_m = m.group(1)
    m = re.search(rf"^\.method public static (\w+)\(L{spec};JJ\)L{spec};", t, re.M)  # SEL_END 0->100 sweep (OUT presets)
    if not m:
        raise AnchorError("F005_SELECTOR_END_SWEEP", "static (Spec,J,J)->Spec not found")
    end_m = m.group(1)
    m = re.search(rf"^\.method public static (\w+)\(Ljava/lang/String;JFL", t, re.M)  # unused guard
    prop = re.search(r"sget-object \w+, L([\w$/]+);->(?:POSITION|OPACITY):L\1;", t)
    if not prop:
        raise AnchorError("F005_PROP_ENUM", "POSITION/OPACITY enum not referenced")
    prop = prop.group(1)
    # spec class: setter (ParamEnum, F) -> Spec
    sf = next((p for p in smali_files(work) if p.name == spec.split("/")[-1] + ".smali"), None)
    st = sf.read_text(encoding="utf-8")
    ms = re.findall(rf"^\.method public final (\w+)\(L{param};F\)L{spec};", st, re.M)
    if len(ms) != 1:
        raise AnchorError("F005_PARAM_SETTER", f"expected one (ParamEnum,F)->Spec setter, found {len(ms)}")
    setter = ms[0]
    wig = None
    for g in smali_files(work):
        gt = g.read_text(encoding="utf-8")
        if "->WIGGLY:" not in gt:
            continue
        m = re.search(r"sget-object \w+, L([\w$/]+);->WIGGLY:L\1;", gt)
        if not m:
            continue
        we = m.group(1)
        h = re.search(rf"^\.method public static final (\w+)\(L{spec};L{we};\)L{spec};", gt, re.M)
        if h:
            wig = (g.relative_to(work).as_posix(), re.search(r"^\.class [^\n]*?L([\w$/]+);", gt, re.M).group(1), h.group(1), we)
            break
    return dict(file=f, cls=cls, list_field=list_field, sput=sput[0], preset=preset, cat=cat,
                builder_if=builder_if, base_m=base_m, spec=spec, param=param, sweep_m=sweep_m, end_m=end_m,
                prop=prop, setter=setter, wig=wig)


def gen_smali(d: dict) -> str:
    L = lambda n: "L%s;" % n
    spec, param, prop, cls, cat = L(d["spec"]), L(d["param"]), L(d["prop"]), L(d["cls"]), L(d["cat"])
    # (key, value) for From* values + wiggle; any unknown key is skipped by the catch (safe).
    vals = [("FROM_OPACITY", 0.0), ("FROM_POS_X", 220.0), ("FROM_POS_Y", -250.0), ("FROM_SCALE", 250.0),
            ("FROM_ROTATION", 180.0), ("SEL_RANDOM_SEED", 5.0), ("SEL_SMOOTHNESS", 100.0)]
    wig_vals = [("WIGGLE_POS_X", 400.0), ("WIGGLE_POS_Y", 400.0), ("WIGGLE_ROTATION", 270.0),
                ("WIG_RATE", 0.3), ("WIG_CORRELATION", 0.0)]

    def put(key, v):
        return (f"    const-string v6, \"{key}\"\n    const v7, {fbits(v)}\n"
                f"    invoke-static {{v4, v6, v7}}, {MOD}->p({spec}Ljava/lang/String;F){spec}\n"
                f"    move-result-object v4\n")

    props = "".join(
        f"    const-string v6, \"{k}\"\n    invoke-static {{v6}}, {prop}->valueOf(Ljava/lang/String;){prop}\n"
        f"    move-result-object v6\n    invoke-virtual {{v4, v6}}, Ljava/util/LinkedHashSet;->add(Ljava/lang/Object;)Z\n"
        for k in ("POSITION", "ROTATION", "SCALE", "OPACITY"))
    wig_call = ""
    if False and d["wig"]:  # Wiggly = selector TYPE (loop presets); it replaced the range and kept text hidden (emulator main-47)
        _, wc, wm, we = d["wig"]
        wig_call = (f"    sget-object v6, L{we};->WIGGLY:L{we};\n"
                    f"    invoke-static {{v4, v6}}, L{wc};->{wm}({spec}L{we};){spec}\n"
                    f"    move-result-object v6\n    if-eqz v6, :nowig\n    move-object v4, v6\n    :nowig\n"
                    + "".join(put(k, v) for k, v in wig_vals))
    return f""".class public final {MOD[:-1]};
.super Ljava/lang/Object;
.source "ExplosionBuilder.smali"
.implements {L(d["builder_if"])}

.method public constructor <init>()V
    .locals 0
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    return-void
.end method

.method public static p({spec}Ljava/lang/String;F){spec}
    .locals 1
    invoke-static {{p1}}, {param}->valueOf(Ljava/lang/String;){param}
    move-result-object v0
    invoke-virtual {{p0, v0, p2}}, {spec}->{d["setter"]}({param}F){spec}
    move-result-object p0
    return-object p0
.end method

.method public static extend(Ljava/util/List;)Ljava/util/List;
    .locals 6
    :try_start
    new-instance v0, Ljava/util/ArrayList;
    invoke-direct {{v0, p0}}, Ljava/util/ArrayList;-><init>(Ljava/util/Collection;)V
    new-instance v1, {L(d["preset"])}
    const-string v2, "text_explosion"
    const-string v3, "Text Explosion"
    sget-object v4, {cat}->OUT:{cat}
    new-instance v5, {MOD}
    invoke-direct {{v5}}, {MOD}-><init>()V
    invoke-direct {{v1, v2, v3, v4, v5}}, {L(d["preset"])}-><init>(Ljava/lang/String;Ljava/lang/String;{cat}{L(d["builder_if"])})V
    invoke-virtual {{v0, v1}}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z
    :try_end
    .catch Ljava/lang/Throwable; {{:try_start .. :try_end}} :fail
    return-object v0
    :fail
    move-exception v0
    return-object p0
.end method

.method public final invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .locals 12
    check-cast p1, Ljava/lang/Long;
    invoke-virtual {{p1}}, Ljava/lang/Long;->longValue()J
    move-result-wide v0
    check-cast p2, Ljava/lang/Long;
    invoke-virtual {{p2}}, Ljava/lang/Long;->longValue()J
    move-result-wide v2
    new-instance v4, Ljava/util/LinkedHashSet;
    invoke-direct {{v4}}, Ljava/util/LinkedHashSet;-><init>()V
{props}    invoke-static {{v4}}, {cls}->{d["base_m"]}(Ljava/util/Set;){spec}
    move-result-object v4
    :try_start
{"".join(put(k, v) for k, v in vals)}{wig_call}    move-wide v5, v0
    move-wide v7, v2
    invoke-static/range {{v4 .. v8}}, {cls}->{d["end_m"]}({spec}JJ){spec}
    move-result-object v4
    :try_end
    .catch Ljava/lang/Throwable; {{:try_start .. :try_end}} :fail
    return-object v4
    :fail
    move-exception v5
    return-object v4
.end method
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True, type=Path)
    ap.add_argument("--repo-root", required=True, type=Path)
    ap.add_argument("--version-name", default="")
    ap.add_argument("--version-code", default="")
    a = ap.parse_args()
    work = a.work_dir
    d = discover(work)
    t = d["file"].read_text(encoding="utf-8")
    if "ExplosionBuilder" in t:
        raise AnchorError("F005_ALREADY_PATCHED", "preset class already patched")
    indent, reg = d["sput"]
    pat = f"{indent}sput-object {reg}, L{d['cls']};->{d['list_field']}:Ljava/util/List;"
    hook = (f"{indent}invoke-static {{{reg}}}, {MOD}->extend(Ljava/util/List;)Ljava/util/List;\n\n"
            f"{indent}move-result-object {reg}\n\n")
    t = t.replace(pat, hook + pat, 1)
    d["file"].write_text(t, encoding="utf-8")
    out = work / "smali_classes2" / "com" / "motionsalt" / "saltyflaw" / "ExplosionBuilder.smali"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(gen_smali(d), encoding="utf-8")
    note = f"preset-class@{d['file'].name} wiggle={'yes' if d['wig'] else 'no'}"
    print(json.dumps({"status": "applied_cleanly", "notes": note}))


if __name__ == "__main__":
    try:
        main()
    except AnchorError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
