#!/usr/bin/env python3
"""F-003: preview channel view switcher (Normal / Red / Green / Blue / Alpha).

Three small hooks, all pattern-based and anchored on unobfuscated framework names, never on
obfuscated identifiers. Fails loudly with an anchor id; refuses to patch twice.

  1. Grid & guides popup (a Jetpack Compose popup): a "Channel view" switch row is inserted before its
     "Cells" row; its callback class (ChannelRowClick) is generated as smali.
  2. Preview render loop (the one class that calls Renderer.onDrawFrame(GL10) and then
     EGL14.eglSwapBuffers): call ChannelView.afterDraw() right after onDrawFrame.
  3. Same class: call ChannelView.reset() right after Renderer.onSurfaceCreated(GL10, EGLConfig).

The export thread calls neither hook, so exported video is never affected.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

FID = "F-003"
CV = "Lcom/motionsalt/saltyflaw/ChannelView;"


class AnchorError(RuntimeError):
    def __init__(self, anchor: str, message: str) -> None:
        super().__init__(f"[{FID}] Anchor '{anchor}' failed: {message}")


def smali_files(work: Path):
    for d in sorted(work.glob("smali*")):
        yield from d.rglob("*.smali")


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def class_of(work: Path, cls_name: str):
    for d in sorted(work.glob("smali*")):
        p = d / (cls_name + ".smali")
        if p.exists():
            return p
    return None


def string_getter(work: Path, text: str):
    """Locate the localized-string table class that holds `text` and the name of its getter.

    Returns (table_class_name, getter_name). Anchored on the visible English string, not on obfuscated names.
    """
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


def patch_compose_row(work: Path) -> str:
    """Insert a 'Channel view' switch row into the Compose 'Grid & guides' popup, right before its 'Cells' row."""
    pinch = string_getter(work, "Pinch to zoom")
    cells = string_getter(work, "Cells")
    if not pinch or not cells:
        raise AnchorError("F003_POPUP_STRINGS", "string table entries 'Pinch to zoom' / 'Cells' not found")
    users = []
    for f in smali_files(work):
        s = read(f)
        if re.search(r"->%s\(\)Ljava/lang/String;" % pinch[1], s) and re.search(r"->%s\(\)Ljava/lang/String;" % cells[1], s):
            users.append(f)
    if len(users) != 1:
        raise AnchorError("F003_POPUP_CLASS", f"expected exactly one class using both getters, found {len(users)}")
    f = users[0]
    t = read(f)
    if "ChannelViewUi" in t:
        raise AnchorError("F003_ALREADY_PATCHED", f"{f.name} already patched")
    cm = re.search(r"^( *)invoke-interface(?:/range)? \{[^}]*\}, L[\w$/]+;->%s\(\)Ljava/lang/String;$" % cells[1], t, re.M)
    if not cm:
        raise AnchorError("F003_CELLS_CALL", "call to the 'Cells' string getter not found")
    before = t[:cm.start()]
    rows = list(re.finditer(
        r"^( *)invoke-static/range \{v(\d+) \.\. v(\d+)\}, (L[\w$/]+;->\w+\(L[\w$/]+;Ljava/lang/String;Ljava/lang/String;Z[^)]*\)V)$",
        before, re.M))
    if not rows:
        raise AnchorError("F003_SWITCH_ROW_CALL", "no switch-row call (icon,String,String,boolean,callback,composer,int) before 'Cells'")
    r = rows[-1]
    if before[r.end():].strip() != "":
        raise AnchorError("F003_ROW_ADJACENT", "the switch row call is not directly before the 'Cells' getter")
    base, last = int(r.group(2)), int(r.group(3))
    if last - base != 6:
        raise AnchorError("F003_ROW_REGS", f"expected 7 argument registers, found {last - base + 1}")
    sig = r.group(4)
    cb = re.search(r"Z(L[\w$/]+;)L[\w$/]+;I\)V$", sig)
    if not cb:
        raise AnchorError("F003_ROW_SIG", f"cannot read callback type from {sig}")
    cbtype = cb.group(1)
    unit = None
    for um in re.finditer(r"sget-object v\d+, (L[\w$/]+;)->(\w+):(L[\w$/]+;)", t):
        if um.group(1) == um.group(3):
            unit = (um.group(1), um.group(2))
            break
    if not unit:
        raise AnchorError("F003_UNIT", "Kotlin Unit singleton not found in the popup class")
    title, sub, chk, cbr, flg = (f"v{base + i}" for i in (1, 2, 3, 4, 6))
    ui = "Lcom/motionsalt/saltyflaw/ChannelViewUi;"
    row = "Lcom/motionsalt/saltyflaw/ChannelRowClick;"
    ins = f"""    invoke-static {{}}, {ui}->rowTitle()Ljava/lang/String;

    move-result-object {title}

    invoke-static {{}}, {ui}->rowSubtitle()Ljava/lang/String;

    move-result-object {sub}

    invoke-static {{}}, {ui}->rowChecked()Z

    move-result {chk}

    new-instance {cbr}, {row}

    invoke-direct {{{cbr}}}, {row}-><init>()V

    const/16 {flg}, 0x180

    invoke-static/range {{v{base} .. v{last}}}, {sig}

"""
    t = t[:cm.start()] + ins + t[cm.start():]
    f.write_text(t, encoding="utf-8")
    smali = f""".class public final {row}
.super Ljava/lang/Object;
.implements {cbtype}

.method public constructor <init>()V
    .locals 0
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    return-void
.end method

.method public invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .locals 1
    invoke-static {{p1}}, {ui}->onRowToggled(Ljava/lang/Object;)V
    sget-object v0, {unit[0]}->{unit[1]}:{unit[0]}
    return-object v0
.end method
"""
    out = f.parent / "com/motionsalt/saltyflaw"
    out.mkdir(parents=True, exist_ok=True)
    (out / "ChannelRowClick.smali").write_text(smali, encoding="utf-8")
    return f"{f.name} (switch row before Cells, regs v{base}..v{last}, callback {cbtype})"


def find_preview_loop(work: Path):
    """The preview thread: calls Renderer.onDrawFrame(GL10) and EGL14.eglSwapBuffers.

    The export thread also uses the same renderer class but never calls onDrawFrame, so the
    only class matching this is the preview loop.
    """
    draw = re.compile(r"^( *)invoke-virtual \{v\d+, v\d+\}, L[\w/$]+;->onDrawFrame\(Ljavax/microedition/khronos/opengles/GL10;\)V$", re.M)
    hits = []
    for f in smali_files(work):
        t = read(f)
        if "->onDrawFrame(Ljavax/microedition/khronos/opengles/GL10;)V" not in t:
            continue
        if "Landroid/opengl/EGL14;->eglSwapBuffers" not in t:
            continue
        if draw.search(t):
            hits.append(f)
    if len(hits) != 1:
        raise AnchorError("F003_PREVIEW_LOOP",
                          f"expected exactly one class calling onDrawFrame(GL10) and eglSwapBuffers, found {len(hits)}")
    return hits[0], draw


def patch_preview(work: Path) -> str:
    f, draw = find_preview_loop(work)
    t = read(f)
    if "ChannelView" in t:
        raise AnchorError("F003_ALREADY_PATCHED", f"{f.name} already patched")
    ms = list(draw.finditer(t))
    if len(ms) != 1:
        raise AnchorError("F003_DRAW_CALL", f"expected one onDrawFrame call in {f.name}, found {len(ms)}")
    m = ms[0]
    swap_pos = t.find("Landroid/opengl/EGL14;->eglSwapBuffers", m.end())
    if swap_pos < 0 or swap_pos - m.end() > 1200:
        raise AnchorError("F003_SWAP_AFTER_DRAW", "eglSwapBuffers does not follow onDrawFrame closely; hook would not run before the swap")
    ins = f"\n\n{m.group(1)}invoke-static {{}}, {CV}->afterDraw()V"
    t = t[:m.end()] + ins + t[m.end():]
    created = list(re.finditer(
        r"^( *)invoke-virtual \{[^}]*\}, L[\w/$]+;->onSurfaceCreated\(Ljavax/microedition/khronos/opengles/GL10;Ljavax/microedition/khronos/egl/EGLConfig;\)V$",
        t, re.M))
    if len(created) != 1:
        raise AnchorError("F003_SURFACE_CREATED",
                          f"expected one onSurfaceCreated call in {f.name}, found {len(created)}")
    c = created[0]
    t = t[:c.end()] + f"\n\n{c.group(1)}invoke-static {{}}, {CV}->reset()V" + t[c.end():]
    f.write_text(t, encoding="utf-8")
    return f.name


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True, type=Path)
    ap.add_argument("--repo-root", required=True, type=Path)
    ap.add_argument("--version-name", default="")
    ap.add_argument("--version-code", default="")
    a = ap.parse_args()
    menu = patch_compose_row(a.work_dir)
    loop = patch_preview(a.work_dir)
    print(json.dumps({"status": "applied_cleanly",
                      "notes": f"menu@{menu} preview-loop@{loop}"}))


if __name__ == "__main__":
    try:
        main()
    except AnchorError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
