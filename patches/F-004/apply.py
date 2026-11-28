#!/usr/bin/env python3
"""F-004: per-selection text styling. Two hooks, both anchor-based (see patches/ANCHORS.md).

 (1) Renderer: in the text-to-bitmap glyph-run drawing method (first Canvas.drawTextRun = FILL paint) call
     TextSpanHook.apply(text, glyphIndex, paint) right before the draw.
 (2) Text tab: after the text row (the composable that shows 'Type text here...'), add a 'Highlight parts'
     row (reusing the app's own row composable) whose tap opens HighlightPartsDialog (own code).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

FID = "F-004"
PKG = "Lcom/motionsalt/saltyflaw"


class AnchorError(RuntimeError):
    def __init__(self, anchor: str, message: str) -> None:
        super().__init__(f"[{FID}] Anchor '{anchor}' failed: {message}")


def smali_files(work: Path):
    for d in sorted(work.glob("smali*")):
        yield from d.rglob("*.smali")


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def string_getter(work: Path, text: str):
    pat = re.compile(r'const-string v\d+, "%s"\s+sput-object v\d+, L([\w$/]+);->(\w+):Ljava/lang/String;' % re.escape(text))
    for f in smali_files(work):
        s = read(f)
        if ('"%s"' % text) not in s:
            continue
        m = pat.search(s)
        if not m:
            continue
        field = m.group(2)
        for mb in re.finditer(r"\.method [^\n]*? (\w+)\(\)Ljava/lang/String;\n(.*?)\.end method", s, re.S):
            if re.search(r"(?:sget-object|iget-object) [^\n]*->%s:Ljava/lang/String;" % field, mb.group(2)):
                return m.group(1), mb.group(1)
    return None


# ---------------------------------------------------------------- (1) renderer
def patch_renderer(work: Path) -> str:
    cands = []
    for f in smali_files(work):
        s = read(f)
        if "->drawTextRun(" not in s:
            continue
        for m in re.finditer(r"^\.method [^\n]*?\(Landroid/graphics/Bitmap;Ljava/lang/String;[^\n]*\n(.*?)^\.end method", s, re.M | re.S):
            body = m.group(1)
            if body.count("Canvas;->drawTextRun(") >= 2 and "clipRect" in body:
                cands.append((f, m))
    if len(cands) != 1:
        raise AnchorError("F004_RENDER_METHOD", f"expected exactly one text-to-bitmap method with >=2 drawTextRun calls, found {len(cands)}")
    f, m = cands[0]
    t = read(f)
    if "TextSpanHook" in t:
        raise AnchorError("F004_ALREADY_PATCHED", f"{f.name} already patched")
    body_start = m.start(1)
    call = re.search(r"^( *)invoke-virtual/range \{v(\d+) \.\. v(\d+)\}, Landroid/graphics/Canvas;->drawTextRun\(Ljava/lang/CharSequence;IIIIFFZLandroid/graphics/Paint;\)V$",
                     t[body_start:m.end(1)], re.M)
    if not call:
        raise AnchorError("F004_DRAW_CALL", "no range-form drawTextRun call in the method")
    a, b = int(call.group(2)), int(call.group(3))
    if b - a != 9:
        raise AnchorError("F004_DRAW_REGS", f"drawTextRun range has {b - a + 1} registers, expected 10")
    text_r, idx_r, paint_r = a + 1, a + 2, a + 9
    if max(text_r, idx_r, paint_r) > 15:
        raise AnchorError("F004_DRAW_REGS_HIGH", "registers above v15 cannot be used in a non-range invoke")
    pos = body_start + call.start()
    ins = (f"    invoke-static {{v{text_r}, v{idx_r}, v{paint_r}}}, {PKG}/TextSpanHook;->apply(Ljava/lang/CharSequence;ILandroid/graphics/Paint;)V\n\n")
    f.write_text(t[:pos] + ins + t[pos:], encoding="utf-8")
    return f"{f.name} (first drawTextRun, v{text_r}/v{idx_r}/v{paint_r})"


# ---------------------------------------------------------------- (2) text tab row
def is_function1(work: Path, cls: str) -> bool:
    """True when `cls` is an interface whose abstract method is invoke(Object)Object (a one-argument lambda type)."""
    for d in sorted(work.glob("smali*")):
        p = d / (cls + ".smali")
        if p.exists():
            t = read(p)
            return ".class public interface abstract" in t and ".method public abstract invoke(Ljava/lang/Object;)Ljava/lang/Object;" in t
    return False


def find_unit(work: Path):
    for f in smali_files(work):
        s = read(f)
        if '"kotlin.Unit"' in s:
            c = re.search(r"^\.class [^\n]*? (L[\w$/]+;)", s, re.M).group(1)
            fld = re.search(r"^\.field public static final (\w+):%s" % re.escape(c), s, re.M)
            if fld:
                return c, fld.group(1)
    raise AnchorError("F004_UNIT", "Kotlin Unit singleton not found")


def patch_text_tab(work: Path) -> str:
    tt = string_getter(work, "Type text here...")
    fn = string_getter(work, "Font")
    if not tt or not fn:
        raise AnchorError("F004_STRINGS", "string table entries 'Type text here...' / 'Font' not found")
    helpers = []
    for f in smali_files(work):
        s = read(f)
        if re.search(r"->%s\(\)Ljava/lang/String;" % tt[1], s) and re.search(r"->%s\(\)Ljava/lang/String;" % fn[1], s):
            helpers.append(f)
    if len(helpers) != 1:
        raise AnchorError("F004_HELPER_CLASS", f"expected one class using both getters, found {len(helpers)}")
    hf = helpers[0]
    hs = read(hf)
    hcls = re.search(r"^\.class [^\n]*? (L[\w$/]+;)", hs, re.M).group(1)

    def method_using(getter):
        out = []
        for mb in re.finditer(r"^\.method public static final (\w+)(\([^)]*\)V)\n(.*?)^\.end method", hs, re.M | re.S):
            if re.search(r"->%s\(\)Ljava/lang/String;" % getter, mb.group(3)):
                out.append((mb.group(1), mb.group(2)))
        return out

    text_rows = method_using(tt[1])
    font_rows = method_using(fn[1])
    if len(text_rows) != 1 or not font_rows:
        raise AnchorError("F004_ROW_METHODS", f"text-row methods={len(text_rows)}, font-row methods={len(font_rows)}")
    tname, tdesc = text_rows[0]
    pm = re.match(r"\(Ljava/lang/String;L[\w$/]+;(L[\w$/]+;)I\)V", tdesc)
    if not pm:
        raise AnchorError("F004_TEXT_ROW_SIG", f"unexpected text-row signature {tdesc} (expected String, Modifier, Composer, int)")
    comp = pm.group(1)
    call_re = re.compile(r"^( *)invoke-static \{v(\d+), v(\d+), v(\d+), v(\d+)\}, %s->%s%s$" % (re.escape(hcls), tname, re.escape(tdesc)), re.M)
    callers = []
    for f in smali_files(work):
        if f == hf:
            continue
        s = read(f)
        if call_re.search(s) and any(("%s->%s(" % (hcls, n)) in s for n, _ in font_rows):
            callers.append(f)
    if len(callers) != 1:
        raise AnchorError("F004_TAB_CLASS", f"expected one class calling the text row and the font row, found {len(callers)}")
    cf = callers[0]
    ct = read(cf)
    if "HighlightRow" in ct:
        raise AnchorError("F004_ALREADY_PATCHED", f"{cf.name} already patched")
    ms = list(call_re.finditer(ct))
    if len(ms) != 1:
        raise AnchorError("F004_TEXT_ROW_CALL", f"{len(ms)} text-row calls in {cf.name}, expected 1")
    m = ms[0]
    text_reg, comp_reg = m.group(2), m.group(4)
    ins = f"\n    invoke-static {{v{text_reg}, v{comp_reg}}}, {PKG}/HighlightRow;->render(Ljava/lang/String;{comp})V\n"
    ct = ct[:m.end()] + ins + ct[m.end():]
    cf.write_text(ct, encoding="utf-8")

    # row composable: unique static (String, String, Z, <callback>, <composer>, I)V
    cands = []
    for f in smali_files(work):
        s = read(f)
        for rm in re.finditer(r"^\.method public static final (\w+)\(Ljava/lang/String;Ljava/lang/String;ZL([\w$/]+);%s I?\)V".replace(" I?", "I") % re.escape(comp), s, re.M):
            if is_function1(work, rm.group(2)):
                cands.append((re.search(r"^\.class [^\n]*? (L[\w$/]+;)", s, re.M).group(1), rm.group(1), rm.group(2)))
    if len(cands) != 1:
        raise AnchorError("F004_ROW_COMPOSABLE", f"expected one (String,String,boolean,callback,composer,int) composable, found {len(cands)}")
    rcls, rname, cbname = cands[0]
    ucls, ufld = find_unit(work)
    out = cf.parent / "com/motionsalt/saltyflaw"
    out.mkdir(parents=True, exist_ok=True)
    (out / "HighlightRow.smali").write_text(f""".class public final {PKG}/HighlightRow;
.super Ljava/lang/Object;

# F-004: draws the 'Highlight parts' row (the app's own row composable) under the text row.
.method public static render(Ljava/lang/String;{comp})V
    .locals 6
    const-string v0, "Highlight parts"
    invoke-static {{p0}}, {PKG}/HighlightHook;->subtitle(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v1
    const/4 v2, 0x0
    new-instance v3, {PKG}/HighlightRowClick;
    invoke-direct {{v3, p0}}, {PKG}/HighlightRowClick;-><init>(Ljava/lang/String;)V
    move-object v4, p1
    const/4 v5, 0x0
    invoke-static/range {{v0 .. v5}}, {rcls}->{rname}(Ljava/lang/String;Ljava/lang/String;ZL{cbname};{comp}I)V
    return-void
.end method
""", encoding="utf-8")
    (out / "HighlightRowClick.smali").write_text(f""".class public final {PKG}/HighlightRowClick;
.super Ljava/lang/Object;
.implements L{cbname};

.field private final text:Ljava/lang/String;

.method public constructor <init>(Ljava/lang/String;)V
    .locals 0
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, {PKG}/HighlightRowClick;->text:Ljava/lang/String;
    return-void
.end method

.method public invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .locals 2
    iget-object v0, p0, {PKG}/HighlightRowClick;->text:Ljava/lang/String;
    invoke-static {{v0}}, {PKG}/HighlightHook;->open(Ljava/lang/String;)V
    sget-object v1, {ucls}->{ufld}:{ucls}
    return-object v1
.end method
""", encoding="utf-8")
    return f"{cf.name} (row after {hcls}->{tname}, row fn {rcls}->{rname}, callback {cbname})"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True, type=Path)
    ap.add_argument("--repo-root", required=True, type=Path)
    ap.add_argument("--version-name", default="")
    ap.add_argument("--version-code", default="")
    a = ap.parse_args()
    r = patch_renderer(a.work_dir)
    t = patch_text_tab(a.work_dir)
    print(json.dumps({"status": "applied_cleanly", "notes": f"renderer@{r} textTab@{t}"}))


if __name__ == "__main__":
    try:
        main()
    except AnchorError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
