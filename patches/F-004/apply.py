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
def patch_renderer_run(work: Path) -> str:
    """Second preview text path: static final (Canvas,String,int,int,X,int,Y,Paint)V that draws ONE glyph run via
    drawTextRun. Used by the per-glyph loop of the text layout builder (the path the preview really takes)."""
    pat = re.compile(r"^\.method [^\n(]*\(Landroid/graphics/Canvas;Ljava/lang/String;II[A-Za-z0-9_/$]+;I[A-Za-z0-9_/$]+;Landroid/graphics/Paint;\)V\n(.*?)^\.end method", re.M | re.S)
    cands = []
    for f in smali_files(work):
        s = read(f)
        if "->drawTextRun(" not in s:
            continue
        for m in pat.finditer(s):
            if m.group(1).count("Canvas;->drawTextRun(") == 1:
                cands.append((f, m))
    if len(cands) != 1:
        raise AnchorError("F004_RUN_METHOD", f"expected exactly one single-drawTextRun glyph-run method (Canvas,String,int,int,X,int,Y,Paint), found {len(cands)}")
    f, m = cands[0]
    t = read(f)
    body = m.group(1)
    if "TextSpanHook" in body:
        raise AnchorError("F004_RUN_ALREADY_PATCHED", f"{f.name} run method already patched")
    lm = re.search(r"^( *)\.locals (\d+)\n", body, re.M)
    if not lm:
        raise AnchorError("F004_RUN_LOCALS", "no .locals line in the glyph-run method")
    n = int(lm.group(2))
    if n < 1 or n + 2 > 15:
        raise AnchorError("F004_RUN_REGS", f".locals {n}: p1/p2 not addressable by a non-range invoke")
    p1, p2 = n + 1, n + 2
    p7 = n + 7
    pos = m.start(1) + lm.end()
    ins = (f"\n    move-object/from16 v0, p7\n\n"
           f"    invoke-static {{v{p1}, v{p2}, v0}}, {PKG}/TextSpanHook;->apply(Ljava/lang/CharSequence;ILandroid/graphics/Paint;)V\n\n")
    f.write_text(t[:pos] + ins + t[pos:], encoding="utf-8")
    return f"{f.name} (glyph-run method, v{p1}/v{p2}/p7=v{p7})"


def patch_layout_wrap(work: Path) -> str:
    """Third preview text path (the one the viewport really uses): the full android StaticLayout factory
    (CharSequence, TextPaint, int, int, TextDirectionHeuristic, Layout.Alignment, ...)StaticLayout. At its entry the
    text is passed through TextSpanHook.wrap, which returns a Spannable carrying ForegroundColorSpans for stored ranges."""
    pat = re.compile(r"^\.method [^\n(]*\(Ljava/lang/CharSequence;Landroid/text/TextPaint;IILandroid/text/TextDirectionHeuristic;Landroid/text/Layout\$Alignment;[^\n)]*\)Landroid/text/StaticLayout;\n(.*?)^\.end method", re.M | re.S)
    cands = []
    for f in smali_files(work):
        s = read(f)
        if "StaticLayout$Builder;->obtain" not in s:
            continue
        for m in pat.finditer(s):
            if "StaticLayout$Builder;->obtain" in m.group(1):
                cands.append((f, m))
    if len(cands) != 1:
        raise AnchorError("F004_LAYOUT_METHOD", f"expected exactly one full StaticLayout factory (CharSequence,TextPaint,int,int,TextDirectionHeuristic,Alignment,...), found {len(cands)}")
    f, m = cands[0]
    t = read(f)
    body = m.group(1)
    if "TextSpanHook" in body:
        raise AnchorError("F004_LAYOUT_ALREADY_PATCHED", f"{f.name} layout factory already patched")
    lm = re.search(r"^( *)\.locals (\d+)\n", body, re.M)
    if not lm:
        raise AnchorError("F004_LAYOUT_LOCALS", "no .locals line in the StaticLayout factory")
    pos = m.start(1) + lm.end()
    ins = (f"\n    invoke-static/range {{p0 .. p0}}, {PKG}/TextSpanHook;->wrap(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;\n\n"
           f"    move-result-object p0\n\n")
    f.write_text(t[:pos] + ins + t[pos:], encoding="utf-8")
    return f"{f.name} (StaticLayout factory entry, p0 wrapped)"


def patch_paragraph_wrap(work: Path) -> str:
    """Fourth path: the text paragraph builder (CharSequence at p9) that constructs the layout object with
    (CharSequence,float,TextPaint,int,TruncateAt,int,boolean,...). The text is wrapped with colour spans right
    before the layout constructor, so every layout built for a stored text carries the span colours."""
    pat = re.compile(r"^\.method [^\n(]*\(IILandroid/text/TextUtils\$TruncateAt;IIIIILjava/lang/CharSequence;\)L[\w/$]+;\n(.*?)^\.end method", re.M | re.S)
    cands = []
    for f in smali_files(work):
        s = read(f)
        if "Landroid/text/TextUtils$TruncateAt;IIIIILjava/lang/CharSequence;" not in s:
            continue
        for m in pat.finditer(s):
            b = m.group(1)
            if "move-object/from16 v1, p9" in b and "invoke-direct/range {v0 .. v14}" in b and "Ljava/lang/CharSequence;FLandroid/text/TextPaint;" in b:
                cands.append((f, m))
    if len(cands) != 1:
        raise AnchorError("F004_PARAGRAPH_METHOD", f"expected exactly one paragraph layout builder (IILTruncateAt;IIIIILCharSequence;), found {len(cands)}")
    f, m = cands[0]
    t = read(f)
    body = m.group(1)
    if "TextSpanHook" in body:
        raise AnchorError("F004_PARAGRAPH_ALREADY_PATCHED", f"{f.name} paragraph builder already patched")
    anchor = "    move-object/from16 v1, p9\n"
    pos = m.start(1) + body.index(anchor) + len(anchor)
    ins = (f"\n    invoke-static {{v1}}, {PKG}/TextSpanHook;->wrap(Ljava/lang/CharSequence;)Ljava/lang/CharSequence;\n\n"
           f"    move-result-object v1\n")
    f.write_text(t[:pos] + ins + t[pos:], encoding="utf-8")
    return f"{f.name} (paragraph builder, v1 wrapped)"


def diag_wrap_drawtext(work: Path, repo_root: Path) -> str:
    """TEMPORARY recon: if patches/F-004/DIAG_ON exists, log every method that draws text (once, with a stack)."""
    if not (repo_root / "patches" / "F-004" / "DIAG_ON").exists():
        return "diag off"
    n = 0
    meth = re.compile(r"^(\.method [^\n]*? (\w+)\([^\n]*\n)(.*?)^\.end method", re.M | re.S)
    for f in smali_files(work):
        s = read(f)
        if not re.search(r"Canvas;->drawText|Layout;->draw\(|Paint;->getTextPath|Canvas;->drawGlyphs|Canvas;->drawPosText", s):
            continue
        cls = re.search(r"^\.class [^\n]*? (L[^;]+);", s, re.M).group(1)
        out, last = [], 0
        for m in meth.finditer(s):
            body = m.group(3)
            if not re.search(r"Canvas;->drawText|Layout;->draw\(|Paint;->getTextPath|Canvas;->drawGlyphs|Canvas;->drawPosText", body):
                continue
            lm = re.search(r"^ *\.locals (\d+)\n", body, re.M)
            if not lm or int(lm.group(1)) < 1:
                continue
            om = re.search(r"^    [a-z][^\n]*\n", body[lm.end():], re.M)
            if not om:
                continue
            pos = m.start(3) + lm.end() + om.start()
            name = f"{cls}.{m.group(2)}"
            ins = f"    const-string v0, \"{name}\"\n\n    invoke-static {{v0}}, {PKG}/SfDiag;->enter(Ljava/lang/String;)V\n\n"
            out.append((pos, ins)); n += 1
        for pos, ins in reversed(out):
            s = s[:pos] + ins + s[pos:]
        if out:
            f.write_text(s, encoding="utf-8")
    return f"diag wrapped {n} methods"


FW_REWRITES = [
    (r"invoke-virtual(/range)? (\{[^}]*\}), Landroid/graphics/Canvas;->drawPath\(Landroid/graphics/Path;Landroid/graphics/Paint;\)V",
     "drawPath", "Landroid/graphics/Canvas;Landroid/graphics/Path;Landroid/graphics/Paint;"),
    (r"invoke-virtual(/range)? (\{[^}]*\}), Landroid/graphics/Canvas;->drawBitmap\(Landroid/graphics/Bitmap;FFLandroid/graphics/Paint;\)V",
     "drawBitmapXY", "Landroid/graphics/Canvas;Landroid/graphics/Bitmap;FFLandroid/graphics/Paint;"),
    (r"invoke-virtual(/range)? (\{[^}]*\}), Landroid/graphics/Canvas;->drawBitmap\(Landroid/graphics/Bitmap;Landroid/graphics/Rect;Landroid/graphics/Rect;Landroid/graphics/Paint;\)V",
     "drawBitmapRR", "Landroid/graphics/Canvas;Landroid/graphics/Bitmap;Landroid/graphics/Rect;Landroid/graphics/Rect;Landroid/graphics/Paint;"),
    (r"invoke-virtual(/range)? (\{[^}]*\}), Landroid/graphics/Canvas;->drawText\(Ljava/lang/String;FFLandroid/graphics/Paint;\)V",
     "drawText", "Landroid/graphics/Canvas;Ljava/lang/String;FFLandroid/graphics/Paint;"),
    (r"invoke-static(/range)? (\{[^}]*\}), Landroid/opengl/GLUtils;->texImage2D\(IILandroid/graphics/Bitmap;I\)V",
     "texImage2D4", "IILandroid/graphics/Bitmap;I"),
    (r"invoke-static(/range)? (\{[^}]*\}), Landroid/opengl/GLUtils;->texImage2D\(IIILandroid/graphics/Bitmap;I\)V",
     "texImage2D5", "IIILandroid/graphics/Bitmap;I"),
]


def diag_framework(work: Path, repo_root: Path) -> str:
    """TEMPORARY recon: route Canvas/GLUtils drawing calls through SfDiag wrappers that log the caller stack (only after a span exists)."""
    if not (repo_root / "patches" / "F-004" / "DIAG_ON").exists():
        return "fw off"
    total = 0
    for f in smali_files(work):
        s = read(f)
        if "Landroid/graphics/Canvas;->draw" not in s and "GLUtils;->texImage2D" not in s:
            continue
        o = s
        for pat, name, desc in FW_REWRITES:
            s, k = re.subn(pat, lambda m: f"invoke-static{m.group(1) or ''} {m.group(2)}, {PKG}/SfDiag;->{name}({desc})V", s)
            total += k
        if s != o:
            f.write_text(s, encoding="utf-8")
    return f"fw rewrote {total} call sites"


def diag_dukqpd(work: Path, repo_root: Path) -> str:
    """TEMPORARY recon: probe every method that takes the text model DuKQPd as a parameter."""
    if not (repo_root / "patches" / "F-004" / "DIAG_ON").exists():
        return "dk off"
    n = 0
    meth = re.compile(r"^(\.method [^\n]*? ([\w$<>]+)\(([^)\n]*)\)[^\n]*\n)(.*?)^\.end method", re.M | re.S)
    for f in smali_files(work):
        s = read(f)
        if "LDuKQPd;" not in s:
            continue
        cls = re.search(r"^\.class [^\n]*? L([^;]+);", s, re.M).group(1)
        edits = []
        for m in meth.finditer(s):
            if m.group(2) in ("<init>", "<clinit>") or "LDuKQPd;" not in m.group(3) or cls == "DuKQPd":
                continue
            body = m.group(4)
            lm = re.search(r"^ *\.locals (\d+)\n", body, re.M)
            if not lm or int(lm.group(1)) < 1:
                continue
            om = re.search(r"^    [a-z][^\n]*\n", body[lm.end():], re.M)
            if not om:
                continue
            pos = m.start(4) + lm.end() + om.start()
            edits.append((pos, f"    const-string v0, \"DK:{cls}.{m.group(2)}\"\n\n    invoke-static {{v0}}, {PKG}/SfDiag;->hit(Ljava/lang/String;)V\n\n"))
        for pos, ins in reversed(edits):
            s = s[:pos] + ins + s[pos:]
        if edits:
            f.write_text(s, encoding="utf-8"); n += len(edits)
    return f"dk probed {n} methods"


PROBES = [("LbnjhuuwC", "KY6znr"), ("LbnjhuuwC", "MT6KOG0"), ("LbnjhuuwC", "SZCC6Zxc"), ("LbnjhuuwC", "HIaYuaO"),
          ("LbnjhuuwC", "HmBcV8tc"), ("LbnjhuuwC", "dZoFh"), ("LbnjhuuwC", "rdC00KvZj"), ("sDnRi", "Mpn9uRRZU"),
          ("sDnRi", "biHeCRgkA"), ("sDnRi", "Cu9VC"), ("t01", "KY6znr")]


def diag_probe(work: Path, repo_root: Path) -> str:
    """TEMPORARY recon (only with patches/F-004/DIAG_ON): log first hits of glyph-pipeline candidates (1.6.0 names)."""
    if not (repo_root / "patches" / "F-004" / "DIAG_ON").exists():
        return "probe off"
    done = []
    for stem, mname in PROBES:
        f = next((p for p in smali_files(work) if p.name == stem + ".smali"), None)
        if f is None:
            continue
        s = read(f)
        for m in re.finditer(rf"^\.method [^\n]*? {mname}\([^\n]*\n(.*?)^\.end method", s, re.M | re.S):
            body = m.group(1)
            lm = re.search(r"^ *\.locals (\d+)\n", body, re.M)
            if not lm or int(lm.group(1)) < 1:
                continue
            om = re.search(r"^    [a-z][^\n]*\n", body[lm.end():], re.M)
            if not om:
                continue
            pos = m.start(1) + lm.end() + om.start()
            ins = f"    const-string v0, \"{stem}.{mname}\"\n\n    invoke-static {{v0}}, {PKG}/SfDiag;->hit(Ljava/lang/String;)V\n\n"
            s = s[:pos] + ins + s[pos:]
            f.write_text(s, encoding="utf-8")
            done.append(f"{stem}.{mname}")
            break
    return "probe " + ",".join(done)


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

    # row composable: the switch-less, whole-row-tappable row clone that F-003 generates (icon, title, subtitle, Z, callback, composer, int)
    rcls = rname = cbname = None
    for f in smali_files(work):
        t2 = read(f)
        rm = re.search(r"^\.method public static final sfChannelRow\((L[\w$/]+;)Ljava/lang/String;Ljava/lang/String;ZL([\w$/]+);%sI\)V" % re.escape(comp), t2, re.M)
        if rm:
            rcls = re.search(r"^\.class [^\n]*? (L[\w$/]+;)", t2, re.M).group(1)
            icon_t, cbname = rm.group(1), rm.group(2)
            break
    if not rcls:
        raise AnchorError("F004_NEEDS_F003_ROW", "row clone sfChannelRow (made by patch F-003, which must run first) not found")
    rname = "sfChannelRow"
    import importlib.util
    spec = importlib.util.spec_from_file_location("f003apply", str(Path(__file__).resolve().parent.parent / "F-003" / "apply.py"))
    f3 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(f3)
    kit = f3.discover_icon_kit(work)
    ucls, ufld = find_unit(work)
    icons = f3.gen_icons(kit, (ucls, ufld)).replace("ChannelIcons", "HighlightIcons").replace('"ChannelView"', '"HighlightParts"')
    icons = icons.replace("# F-003: own 'channel view' icon (three overlapping circles, same stroke style as the app's icons).",
                          "# F-004: own 'highlight parts' icon (two overlapping circles, app icon stroke style). Placeholder art.")
    ci = icons.index("    const/high16 v1, 0x41100000")
    cj = icons.index("    :ret")
    icons = icons[:ci] + f"""    const/high16 v1, 0x41100000    # 9.0f
    const/high16 v2, 0x41400000    # 12.0f
    const/high16 v3, 0x40a00000    # 5.0f
    invoke-static {{p1, v1, v2, v3}}, {kit['pcls']}->{kit['circle']}({kit['pb']}FFF)V
    const/high16 v1, 0x41700000    # 15.0f
    invoke-static {{p1, v1, v2, v3}}, {kit['pcls']}->{kit['circle']}({kit['pb']}FFF)V
""" + icons[cj:]
    out = cf.parent / "com/motionsalt/saltyflaw"
    out.mkdir(parents=True, exist_ok=True)
    (out / "HighlightIcons.smali").write_text(icons, encoding="utf-8")
    iv = kit["iv"]
    (out / "HighlightRow.smali").write_text(f""".class public final {PKG}/HighlightRow;
.super Ljava/lang/Object;

# F-004: 'Highlight parts' row under the text row: whole-row tap opens the Highlight Parts window (no switch).
.method public static render(Ljava/lang/String;{comp})V
    .locals 8
    invoke-static {{}}, {PKG}/HighlightIcons;->get(){iv}
    move-result-object v0
    const-string v1, "Highlight parts"
    invoke-static {{p0}}, {PKG}/HighlightHook;->subtitle(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v2
    const/4 v3, 0x0
    new-instance v4, {PKG}/HighlightRowClick;
    invoke-direct {{v4, p0}}, {PKG}/HighlightRowClick;-><init>(Ljava/lang/String;)V
    move-object v5, p1
    const/4 v6, 0x0
    invoke-static/range {{v0 .. v6}}, {rcls}->{rname}({icon_t}Ljava/lang/String;Ljava/lang/String;ZL{cbname};{comp}I)V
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
    return f"{cf.name} (row after {hcls}->{tname}, row clone {rcls}->{rname}, callback {cbname})"


# ---------------------------------------------------------------- (3) selection tracker + (4) style copy hook
def patch_textfieldvalue(work: Path) -> str:
    """Anchor: the Compose TextFieldValue class (toString starts with \"TextFieldValue(text='\")."""
    hits = [f for f in smali_files(work) if "TextFieldValue(text=" in read(f)]
    hits = [f for f in hits if re.search(r"^\.class [^\n]*L" + re.escape(f.stem) + r";", read(f), re.M)]
    if len(hits) != 1:
        raise AnchorError("F004_TEXTFIELDVALUE", f"expected exactly one class with TextFieldValue(text=, found {len(hits)}")
    f = hits[0]
    t = read(f)
    if "SelectionTracker" in t:
        raise AnchorError("F004_ALREADY_PATCHED", f"{f.name} already patched")
    cls = f.stem
    m = re.search(r"(\.method public constructor <init>\(L[\w$/]+;JL[\w$/]+;\)V\n\s*\.locals \d+\n\s*invoke-direct \{p0\}, Ljava/lang/Object;-><init>\(\)V\n)", t)
    if not m:
        raise AnchorError("F004_TFV_CTOR", f"primary constructor (AnnotatedString, J, TextRange) not found in {f.name}")
    ins = f"\n    invoke-static {{p1, p2, p3}}, {PKG}/SelectionTracker;->onValue(Ljava/lang/Object;J)V\n"
    f.write_text(t[:m.end(1)] + ins + t[m.end(1):], encoding="utf-8")
    return f"{cls} ctor"


def patch_text_model_copy(work: Path) -> str:
    """Anchor: text model class (toString 'Text(text=', ', fontSize=', ', color=') and its static Kotlin copy
    method (self, 16 params, int mask -> self type). Fields are found from the mask tests (bit0 text, bit1 size,
    bit2 colour, bit5 weight, bit9 font family), not from names."""
    hits = []
    for f in smali_files(work):
        t = read(f)
        if '"Text(text="' in t and '", fontSize="' in t and '", color="' in t:
            hits.append(f)
    if len(hits) != 1:
        raise AnchorError("F004_MODEL_CLASS", f"expected exactly one text model class, found {len(hits)}")
    f = hits[0]
    cls = f.stem
    t = read(f)
    if "StyleCopyHook" in t:
        raise AnchorError("F004_ALREADY_PATCHED", f"{f.name} already patched")
    mm = re.search(r"(\.method public static \w+\(L%s;[^\n]*I\)L%s;\n)(\s*\.locals (\d+)\n)(.*?)(\.end method)" % (cls, cls), t, re.S)
    if not mm:
        raise AnchorError("F004_COPY_METHOD", f"static copy method of {cls} not found")
    body = mm.group(4)
    fields = {}
    for bit in (0x1, 0x2, 0x4, 0x20, 0x200):
        r = re.search(r"and-int/lit(?:8|16) v\d+, v\d+, 0x%x\n\s*(?:\.line \d+\n\s*)?if-eqz v\d+, :\w+\n\s*(?:\.line \d+\n\s*)?(iget(?:-object|-wide)?) v\d+, v0, L%s;->(\w+):([^\n]+)" % (bit, cls), body)
        if not r:
            raise AnchorError("F004_COPY_MASK", f"no field load found for mask bit 0x{bit:x} in {cls} copy")
        fields[bit] = (r.group(1), r.group(2), r.group(3))
    if fields[0x1][2] != "Ljava/lang/String;" or fields[0x2][2] != "F" or fields[0x4][2] != "J" or fields[0x200][2] != "Ljava/lang/String;":
        raise AnchorError("F004_COPY_TYPES", f"unexpected field types {fields}")
    wtype = fields[0x20][2]
    def loads(regs, base):
        a, b, c, d, e = regs
        return (f"    iget-object v{a}, {base}, L{cls};->{fields[0x1][1]}:Ljava/lang/String;\n"
                f"    iget v{b}, {base}, L{cls};->{fields[0x2][1]}:F\n"
                f"    iget-wide v{c}, {base}, L{cls};->{fields[0x4][1]}:J\n"
                f"    iget-object v{d}, {base}, L{cls};->{fields[0x20][1]}:{wtype}\n"
                f"    iget-object v{e}, {base}, L{cls};->{fields[0x200][1]}:Ljava/lang/String;\n")
    nloc = int(mm.group(3))
    old_reg = nloc  # new local, holds the source model
    start = ("    move-object/from16 v%d, p0\n" % old_reg + "    move-object/from16 v6, p0\n" + loads((0, 1, 2, 4, 5), "v6") +
             f"    invoke-static/range {{v0 .. v5}}, {PKG}/StyleCopyHook;->begin(Ljava/lang/String;FJLjava/lang/Object;Ljava/lang/String;)V\n\n")
    # end: right before the final return-object v0
    rets = list(re.finditer(r"\n(\s*)return-object v0\n", body))
    if len(rets) != 1:
        raise AnchorError("F004_COPY_RETURN", f"expected exactly one 'return-object v0' in copy of {cls}, found {len(rets)}")
    end = ("\n" + loads((1, 2, 3, 5, 6), "v0") +
           f"    invoke-static/range {{v1 .. v6}}, {PKG}/StyleCopyHook;->end(Ljava/lang/String;FJLjava/lang/Object;Ljava/lang/String;)Z\n"
           "    move-result v1\n    if-eqz v1, :sf_keep_new\n"
           # span stored: keep the OLD look but hand back a model that is not equal to the old one (size flipped by 1 ULP),
           # otherwise the state flow drops the update and the cached preview bitmap is never redrawn
           f"    move-object/from16 v4, v{old_reg}\n"
           f"    iget v1, v4, L{cls};->{fields[0x2][1]}:F\n"
           f"    invoke-static {{v1}}, {PKG}/StyleCopyHook;->nudge(F)F\n"
           "    move-result v1\n"
           f"    iput v1, v0, L{cls};->{fields[0x2][1]}:F\n"
           f"    iget-wide v2, v4, L{cls};->{fields[0x4][1]}:J\n"
           f"    iput-wide v2, v0, L{cls};->{fields[0x4][1]}:J\n"
           f"    iget-object v2, v4, L{cls};->{fields[0x20][1]}:{wtype}\n"
           f"    iput-object v2, v0, L{cls};->{fields[0x20][1]}:{wtype}\n"
           f"    iget-object v2, v4, L{cls};->{fields[0x200][1]}:Ljava/lang/String;\n"
           f"    iput-object v2, v0, L{cls};->{fields[0x200][1]}:Ljava/lang/String;\n"
           "    :sf_keep_new\n")
    nb = body[:rets[0].start()] + end + body[rets[0].start():]
    newm = mm.group(1) + f"    .locals {nloc + 1}\n\n" + start + nb + mm.group(5)
    f.write_text(t[:mm.start()] + newm + t[mm.end():], encoding="utf-8")
    return f"{cls} copy, fields {[v[1] for v in fields.values()]}"


def patch_glyph_draw(work: Path) -> str:
    """Fifth path (the real one): the per-glyph draw method of the raster text renderer. Signature shape
    static (DrawScope, int idx, float, float, PaintHolder, Layout, String text, float, int, GlyphStyle, int)V; it
    measures with Paint.measureText and uses String.charAt(idx). Before the first instruction we recolour every
    Paint field of PaintHolder for the glyph at idx via TextSpanHook.apply (FILL paints only; base colour restored
    by the hook's SEEN bookkeeping on the next glyph)."""
    sig = re.compile(r"^\.method [^\n]*static [^\n]*?(\w+)\(L[\w/$]+;IFFL([\w/$]+);L[\w/$]+;Ljava/lang/String;FIL[\w/$]+;I\)V\n(.*?)^\.end method", re.M | re.S)
    cands = []
    for f in smali_files(work):
        s = read(f)
        if "Ljava/lang/String;FIL" not in s:
            continue
        for m in sig.finditer(s):
            b = m.group(3)
            if "Landroid/graphics/Paint;->measureText(Ljava/lang/String;)F" in b and "Ljava/lang/String;->charAt(I)C" in b and "BlurMaskFilter" in b:
                cands.append((f, m))
    if len(cands) != 1:
        raise AnchorError("F004_GLYPH_DRAW_METHOD", f"expected exactly one per-glyph text draw method (DrawScope,I,F,F,Holder,Layout,String,F,I,Style,I)V, found {len(cands)}")
    f, m = cands[0]
    holder = m.group(2)
    hf = None
    for g in smali_files(work):
        if g.stem == holder:
            hf = g
            break
    if hf is None:
        raise AnchorError("F004_GLYPH_PAINT_HOLDER", f"paint holder class {holder} not found")
    fields = re.findall(r"^\.field [^\n]*?(\w+):Landroid/graphics/Paint;", read(hf), re.M)
    if not fields:
        raise AnchorError("F004_GLYPH_PAINT_HOLDER", f"{holder} has no Paint fields")
    t = read(f)
    body = m.group(3)
    if "TextSpanHook" in body:
        raise AnchorError("F004_GLYPH_ALREADY_PATCHED", f"{f.name} glyph draw already patched")
    mi = re.search(r"^    (?!\.)[a-z][^\n]*\n", body, re.M)
    pos = m.start(3) + mi.start()
    lines = ["    move-object/from16 v0, p6\n", "    move/from16 v1, p1\n", "    move-object/from16 v3, p4\n"]
    for name in fields:
        lines.append(f"    iget-object v2, v3, L{holder};->{name}:Landroid/graphics/Paint;\n")
        lines.append(f"    invoke-static {{v0, v1, v2}}, {PKG}/TextSpanHook;->apply(Ljava/lang/CharSequence;ILandroid/graphics/Paint;)V\n")
    f.write_text(t[:pos] + "".join(lines) + t[pos:], encoding="utf-8")
    return f"{f.name}.{m.group(1)} (glyph draw; holder {holder}: {','.join(fields)})"


def patch_text_override(work: Path) -> str:
    """F-004 (own renderer): at the start of the text/shape layer draw method (td5dR1AD in 1.6.0), when the layer content
    is a text model whose text has stored spans, draw it ourselves with TextOverride.draw (per-range font/colour/size/
    weight) and return. Otherwise the original code runs untouched. Names below are the 1.6.0 anchors; every one is
    verified, a miss fails loudly."""
    sig = re.compile(r"^\.method public ([\w$]+)\(L([\w$]+);L([\w$]+);L[\w$]+;L[\w$]+;L([\w$]+);L[\w$]+;L[\w$]+;JL[\w$]+;L[\w$]+;I\)V\n(.*?)^\.end method", re.M | re.S)
    cands = []
    for f in smali_files(work):
        s = read(f)
        if "->JRlVn4f:LYyDSzU9d;" not in s:
            continue
        for m in sig.finditer(s):
            b = m.group(5)
            if "LAbCk1;->jGzDquGpG" in b and "LgaPqQlT;->vrK4gU(LDuKQPd;JZ)" in b and "instance-of v1, v5, LDuKQPd;" in b:
                cands.append((f, m))
    if len(cands) != 1:
        raise AnchorError("F004_TEXT_LAYER_DRAW", f"expected exactly one text-layer draw method (calls AbCk1.jGzDquGpG and gaPqQlT.vrK4gU), found {len(cands)}")
    f, m = cands[0]
    t = read(f)
    body = m.group(5)
    if "TextOverride" in body:
        raise AnchorError("F004_TEXT_OVERRIDE_ALREADY_PATCHED", f.name)
    need = ["Lrb0;->rdC00KvZj()LL1QvCB3O;", "LvqK2GbK;->fzZ6OQ2f(LL1QvCB3O;)Landroid/graphics/Canvas;", "LqK4un;->SxeTCYIx(I)J",
            "LeeHYKftpN;->jYZG4Lgv(J)F", "LKR2XxHdAY;->fzZ6OQ2f()LxF8XICOE;", "LxF8XICOE;->v1mQyGQ4()F", "LxF8XICOE;->fzZ6OQ2f()F",
            "LcUUiVm66;->l5z18uwsb(J)J", "LBS1bVLk;->fzZ6OQ2f:J", "LpMq06i;->invoke(Ljava/lang/Object;)Ljava/lang/Object;"]
    for n in need:
        if n not in body:
            raise AnchorError("F004_TEXT_OVERRIDE_ANCHOR", f"expected '{n}' in the text-layer draw method")
    mx = re.search(r"invoke-interface/range \{p1 \.\. p1\}, (L[\w$]+;->\w+\(\)Lrb0;)", body)
    if not mx:
        raise AnchorError("F004_TEXT_OVERRIDE_ANCHOR", "DrawScope->canvas-holder call not found")
    scope_call = mx.group(1)
    mi = re.search(r"^    (?!\.)[a-z][^\n]*\n", body, re.M)
    pos = m.start(5) + mi.start()
    P = PKG
    code = f"""    move-object/from16 v1, p2
    iget-object v0, v1, LKR2XxHdAY;->JRlVn4f:LYyDSzU9d;
    instance-of v2, v0, LDuKQPd;
    if-eqz v2, :sf_skip
    if-eqz p7, :sf_skip
    check-cast v0, LDuKQPd;
    iget-object v3, v0, LDuKQPd;->fzZ6OQ2f:Ljava/lang/String;
    invoke-static {{v3}}, {P}/TextOverride;->has(Ljava/lang/String;)Z
    move-result v2
    if-eqz v2, :sf_skip
    move-object/from16 v21, v3
    move-object/from16 v4, p1
    invoke-interface {{v4}}, {scope_call}
    move-result-object v5
    invoke-virtual {{v5}}, Lrb0;->rdC00KvZj()LL1QvCB3O;
    move-result-object v5
    invoke-static {{v5}}, LvqK2GbK;->fzZ6OQ2f(LL1QvCB3O;)Landroid/graphics/Canvas;
    move-result-object v5
    move-object/from16 v20, v5
    invoke-virtual {{v1}}, LKR2XxHdAY;->fzZ6OQ2f()LxF8XICOE;
    move-result-object v6
    invoke-virtual {{v6}}, LxF8XICOE;->v1mQyGQ4()F
    move-result v7
    move/from16 v22, v7
    invoke-virtual {{v6}}, LxF8XICOE;->fzZ6OQ2f()F
    move-result v7
    move/from16 v23, v7
    const/4 v8, 0x1
    invoke-static/range {{v8 .. v8}}, LqK4un;->SxeTCYIx(I)J
    move-result-wide v8
    invoke-interface {{v4, v8, v9}}, LeeHYKftpN;->jYZG4Lgv(J)F
    move-result v7
    move/from16 v24, v7
    iget v7, v0, LDuKQPd;->v1mQyGQ4:F
    move/from16 v25, v7
    iget-object v7, v0, LDuKQPd;->VcEHm:Ljava/lang/String;
    move-object/from16 v26, v7
    iget-object v7, v0, LDuKQPd;->vrK4gU:Lei6leFe;
    invoke-virtual {{v7}}, Lei6leFe;->v1mQyGQ4()I
    move-result v7
    move/from16 v27, v7
    iget-object v7, v0, LDuKQPd;->YAIuae:Lkc8VP1;
    move-object/from16 v28, v7
    iget v7, v0, LDuKQPd;->dIMoPdwA:F
    move/from16 v29, v7
    iget-object v7, v0, LDuKQPd;->URJ8dKDdJ:LeX5Hta;
    move-object/from16 v30, v7
    iget-wide v6, v0, LDuKQPd;->cXGPd:J
    invoke-static {{v6, v7}}, LcUUiVm66;->l5z18uwsb(J)J
    move-result-wide v6
    new-instance v8, LBS1bVLk;
    invoke-direct {{v8, v6, v7}}, LBS1bVLk;-><init>(J)V
    move-object/from16 v9, p5
    invoke-interface {{v9, v8}}, LpMq06i;->invoke(Ljava/lang/Object;)Ljava/lang/Object;
    move-result-object v8
    check-cast v8, LBS1bVLk;
    iget-wide v6, v8, LBS1bVLk;->fzZ6OQ2f:J
    invoke-static {{v6, v7}}, LcUUiVm66;->htdfeW(J)I
    move-result v7
    move/from16 v31, v7
    const-string v7, "U8NqM"
    move-object/from16 v32, v7
    const-string v7, "v1mQyGQ4"
    move-object/from16 v33, v7
    invoke-static/range {{v20 .. v33}}, {P}/TextOverride;->draw(Landroid/graphics/Canvas;Ljava/lang/String;FFFFLjava/lang/String;ILjava/lang/Object;FLjava/lang/Object;ILjava/lang/String;Ljava/lang/String;)Z
    move-result v2
    if-eqz v2, :sf_skip
    return-void
    :sf_skip
"""
    f.write_text(t[:pos] + code + t[pos:], encoding="utf-8")
    return f"{f.name}.{m.group(1)} (text-layer draw override)"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True, type=Path)
    ap.add_argument("--repo-root", required=True, type=Path)
    ap.add_argument("--version-name", default="")
    ap.add_argument("--version-code", default="")
    a = ap.parse_args()
    r = patch_renderer(a.work_dir)
    r2 = patch_renderer_run(a.work_dir)
    r3 = patch_layout_wrap(a.work_dir)
    r4 = patch_paragraph_wrap(a.work_dir)
    r5 = patch_glyph_draw(a.work_dir) + ' ' + patch_text_override(a.work_dir)
    dg = diag_wrap_drawtext(a.work_dir, a.repo_root) + ' ' + diag_probe(a.work_dir, a.repo_root) + ' ' + diag_framework(a.work_dir, a.repo_root) + ' ' + diag_dukqpd(a.work_dir, a.repo_root)
    t = patch_textfieldvalue(a.work_dir)
    c = patch_text_model_copy(a.work_dir)
    print(json.dumps({"status": "applied_cleanly", "notes": f"renderer@{r} run@{r2} layout@{r3} para@{r4} glyph@{r5} {dg} tfv@{t} copy@{c}"}))


if __name__ == "__main__":
    try:
        main()
    except AnchorError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
