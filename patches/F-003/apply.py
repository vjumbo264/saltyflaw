#!/usr/bin/env python3
"""F-003: preview channel view switcher (Normal / Red / Green / Blue / Alpha).

Three small hooks, all pattern-based and anchored on unobfuscated framework names, never on
obfuscated identifiers. Fails loudly with an anchor id; refuses to patch twice.

  1. Grid-button popup (com.ryn.keyflaw.playback.TimelineMenuButton.run): call
     ChannelView.addMenuItems(popup) right before PopupMenu.show().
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


def patch_menu(work: Path) -> str:
    f = next((p for p in smali_files(work)
              if p.name == "TimelineMenuButton.smali" and "keyflaw/playback" in p.as_posix()), None)
    if f is None:
        raise AnchorError("F003_MENU_CLASS", "com/ryn/keyflaw/playback/TimelineMenuButton.smali not found")
    t = read(f)
    if "ChannelView" in t:
        raise AnchorError("F003_ALREADY_PATCHED", "TimelineMenuButton already patched")
    run = re.search(r"\.method public final run\(\)V.*?\.end method", t, re.S)
    if not run:
        raise AnchorError("F003_MENU_RUN", "TimelineMenuButton.run()V not found")
    body = run.group(0)
    new_inst = re.search(r"new-instance (v\d+), Landroid/widget/PopupMenu;", body)
    shows = list(re.finditer(r"^( *)invoke-virtual \{(v\d+)\}, Landroid/widget/PopupMenu;->show\(\)V$", body, re.M))
    if not new_inst or len(shows) != 1:
        raise AnchorError("F003_MENU_SHOW",
                          f"run() must create one android.widget.PopupMenu and call show() once (found {len(shows)} show calls)")
    reg = shows[0].group(2)
    if int(reg[1:]) > 15:
        raise AnchorError("F003_MENU_SHOW", f"PopupMenu register {reg} too high for invoke-static")
    ins = f"{shows[0].group(1)}invoke-static {{{reg}}}, {CV}->addMenuItems(Landroid/widget/PopupMenu;)V\n\n"
    new_body = body[:shows[0].start()] + ins + body[shows[0].start():]
    f.write_text(t.replace(body, new_body), encoding="utf-8")
    return f.name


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
    menu = patch_menu(a.work_dir)
    loop = patch_preview(a.work_dir)
    print(json.dumps({"status": "applied_cleanly",
                      "notes": f"menu@{menu} preview-loop@{loop}"}))


if __name__ == "__main__":
    try:
        main()
    except AnchorError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
