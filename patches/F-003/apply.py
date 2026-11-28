#!/usr/bin/env python3
"""F-003: preview channel view switcher (Normal / Red / Green / Blue / Alpha).

Three small hooks, all pattern-based and anchored on unobfuscated framework names, never on
obfuscated identifiers. Fails loudly with an anchor id; refuses to patch twice.

  1. Grid & guides popup (a Jetpack Compose popup): ONE "Channel view" row is inserted before its "Cells" row.
     It is a copy of the popup's own switch-row composable with the switch removed (so no toggle is shown);
     tapping it opens the dropdown (ChannelDropdown, own code). Its callback class is generated as smali.
  2. Preview render loop (the one class that calls Renderer.onDrawFrame(GL10) and then
     EGL14.eglSwapBuffers): call ChannelView.afterDraw() right after onDrawFrame.
  3. Same class: call ChannelView.reset() right after Renderer.onSurfaceCreated(GL10, EGLConfig).
  4. The preview thread class constructor: ChannelRedraw.attach(this) so a channel change wakes the (on-demand)
     preview render loop; without it nothing is redrawn until the next edit and the preview looks unchanged.

  5. Renderer class (the one implementing GLSurfaceView$Renderer): glClearColor(r,g,b,a) calls whose alpha register
     differs from the red register (the project-background and letterbox clears; offscreen zero-clears pass the
     same register four times and are left alone) are redirected to ChannelView.clearColor, which uses alpha 0 in
     Alpha view on the preview thread only. Without it the opaque background made Alpha view solid white.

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
    sect = f"Lcom/motionsalt/saltyflaw/ChannelSection;"
    comp = f"v{base + 5}"
    ins = f"    invoke-static {{{comp}}}, {sect}->render({sig_comp(sig)})V\n\n"
    kit = discover_compose_kit(work, sig_comp(sig), f)
    icon = discover_icon_kit(work)
    rowfn = clone_row_without_switch(work, sig)
    t = t[:cm.start()] + ins + t[cm.start():]
    f.write_text(t, encoding="utf-8")
    out = f.parent / "com/motionsalt/saltyflaw"
    out.mkdir(parents=True, exist_ok=True)
    (out / "ChannelSection.smali").write_text(gen_section(kit, unit, icon['iv'], rowfn), encoding="utf-8")
    (out / "ChannelRowClick.smali").write_text(gen_row_click(kit, cbtype, unit, work), encoding="utf-8")
    (out / "ChannelIcons.smali").write_text(gen_icons(icon, unit), encoding="utf-8")
    return f"{f.name} (Channel view dropdown row before Cells, composer v{base + 5}, callback {cbtype})"


def clone_row_without_switch(work: Path, sig: str) -> str:
    """Append a copy of the popup's switch-row composable, minus its switch, to the class that defines it.

    `sig` is the call target found before the 'Cells' row, e.g. 'LrWL1s0;->YAIuae(Lzi2pkN;...)V'.
    The copy (sfChannelRow) keeps the row layout, icon, title, subtitle and the whole-row toggleable
    behaviour (tap anywhere), but drops (a) the trailing Switch visual (one call taking (Z, composer, I)) and
    (b) the recomposition-scope registration that would re-invoke the ORIGINAL row (and bring the switch back).
    Done at build time from the fresh decompile; nothing of the original is stored in the repo.
    Returns the call target of the clone.
    """
    m = re.match(r"(L[\w$/]+;)->(\w+)\((.*)\)V$", sig)
    if not m:
        raise AnchorError("F003_ROW_SIG", f"cannot split row call target {sig}")
    cls, name, args = m.groups()
    cf = class_of(work, cls[1:-1])
    if cf is None:
        raise AnchorError("F003_ROW_CLASS", f"class {cls} not found")
    ct = read(cf)
    if "sfChannelRow" in ct:
        raise AnchorError("F003_ALREADY_PATCHED", f"{cf.name} already has sfChannelRow")
    mm = re.search(r"\.method public static final %s\(%s\)V\n.*?\.end method\n" % (re.escape(name), re.escape(args)), ct, re.S)
    if not mm:
        raise AnchorError("F003_ROW_BODY", f"body of {cls}->{name} not found")
    body = mm.group(0).replace(f"static final {name}(", "static final sfChannelRow(", 1)
    comp = re.escape(sig_comp(sig))
    sw = list(re.finditer(r"\n    invoke-static \{[^}]*\}, L[\w$/]+;->\w+\(Z%sI\)V\n" % comp, body))
    if len(sw) != 1:
        raise AnchorError("F003_ROW_SWITCH", f"expected exactly one trailing switch call (Z,composer,I)V in {name}, found {len(sw)}")
    body = body[:sw[0].start()] + "\n" + body[sw[0].end():]
    puts = list(re.finditer(r"\n    iput-object (v\d+), (v\d+), L[\w$/]+;->\w+:L[\w$/]+;\n", body))
    if not puts:
        raise AnchorError("F003_ROW_SCOPE", f"recomposition-scope registration not found at the end of {name}")
    last = puts[-1]
    start = body.rfind(f"\n    if-eqz {last.group(2)}, :", 0, last.start())
    region = body[start:last.end()] if start >= 0 else ""
    if start < 0 or "new-instance" not in region or "return" in region or region.count("invoke-direct") != 1:
        raise AnchorError("F003_ROW_SCOPE", f"unexpected shape of the scope registration at the end of {name}")
    body = body[:start] + "\n" + body[last.end():]
    cf.write_text(ct.rstrip("\n") + "\n\n# F-003: copy of the switch row without its switch\n" + body, encoding="utf-8")
    return f"{cls}->sfChannelRow({args})V"


def sig_comp(sig: str) -> str:
    m = re.search(r"(L[\w$/]+;)I\)V$", sig)
    if not m:
        raise AnchorError("F003_ROW_SIG", f"cannot read composer type from {sig}")
    return m.group(1)


def discover_compose_kit(work: Path, composer: str, popup: Path) -> dict:
    """Find, by code shape, the Compose runtime calls needed to remember a MutableState and open/close a group.

    Shape (what the compiler emits for remember { mutableStateOf(false) }): rememberedValue(), compare with
    the Composer.Empty sentinel, mutableStateOf(Boolean.FALSE), updateRememberedValue(), cast to MutableState.
    """
    pat = re.compile(
        r"invoke-virtual \{(v\d+)\}, (?P<C>L[\w$/]+;)->(?P<rem>\w+)\(\)Ljava/lang/Object;\s+move-result-object (?P<r>v\d+)\s+"
        r"sget-object (?P<e>v\d+), (?P<EC>L[\w$/]+;)->(?P<EF>\w+):(?P<ET>L[\w$/]+;)\s+if-ne (?P=r), (?P=e), :(?P<l>\w+)\s+"
        r"sget-object (?P<b>v\d+), Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;\s+invoke-static \{(?P=b)\}, (?P<SC>L[\w$/]+;)->(?P<SM>\w+)"
        r"\(Ljava/lang/Object;\)(?P<ST>L[\w$/]+;)\s+move-result-object (?P<s>v\d+)\s+invoke-virtual \{\1, (?P=s)\}, (?P=C)->(?P<upd>\w+)"
        r"\(Ljava/lang/Object;\)V\s+:(?P=l)\s+check-cast (?P=r), (?P<MS>L[\w$/]+;)")
    from collections import Counter
    cnt = Counter()
    for f in smali_files(work):
        for m in pat.finditer(read(f)):
            d = m.groupdict()
            if d["C"] == composer:
                cnt[tuple(d[k] for k in ("rem", "EC", "EF", "ET", "SC", "SM", "ST", "upd", "MS"))] += 1
    if not cnt:
        raise AnchorError("F003_REMEMBER_STATE", "remember{mutableStateOf} code shape not found")
    rem, ec, ef, et, sc, sm, st, upd, ms = cnt.most_common(1)[0][0]
    # group start/end used by the popup's own conditional blocks
    gs, ge = Counter(), Counter()
    ptxt = read(popup)
    cre = re.escape(composer)
    for m in re.finditer(r"const(?:/16)? v\d+, -?0x[0-9a-f]+\s+invoke-virtual \{v\d+, v\d+\}, %s->(\w+)\(I\)V" % cre, ptxt):
        gs[m.group(1)] += 1
    for m in re.finditer(r"invoke-virtual \{v\d+, v\d+\}, %s->(\w+)\(Z\)V" % cre, ptxt):
        ge[m.group(1)] += 1
    if not gs or not ge:
        raise AnchorError("F003_GROUP_CALLS", "replace-group start (I)V / end (Z)V not found on the composer")
    ms_text = None
    for f in smali_files(work):
        if f.name == ms[1:-1] + ".smali":
            ms_text = read(f)
    if not ms_text or "setValue(Ljava/lang/Object;)V" not in ms_text:
        raise AnchorError("F003_MUTABLESTATE", f"{ms} has no setValue(Object)V")
    sup = re.search(r"\.implements (L[\w$/]+;)", ms_text)
    if not sup:
        raise AnchorError("F003_STATE_IFACE", f"{ms} does not implement a State interface")
    return dict(comp=composer, rem=rem, ec=ec, ef=ef, et=et, sc=sc, sm=sm, st=st, upd=upd, ms=ms, state=sup.group(1),
                gs=gs.most_common(1)[0][0], ge=ge.most_common(1)[0][0])


def discover_icon_kit(work: Path) -> dict:
    """Icon building blocks of the app's own vector-icon DSL (anchored on the unobfuscated icon name 'GuideThirds')."""
    fac = None
    for f in smali_files(work):
        m = re.search(r'const-string v\d+, "GuideThirds"\s+invoke-static \{v\d+, p0\}, (L[\w$/]+;)->(\w+)\(Ljava/lang/String;(L[\w$/]+;)\)(L[\w$/]+;)', read(f))
        if m:
            fac = m.groups()
            break
    if not fac:
        raise AnchorError("F003_ICON_FACTORY", "icon factory (Ljava/lang/String;Function1)ImageVector not found via 'GuideThirds'")
    fcls, fm, fn, iv = fac
    ft = read(class_of(work, fcls[1:-1]))
    mm = re.search(r"\.method public static (?:final )?%s\(Ljava/lang/String;%s\)%s(.*?)\.end method" % (fm, re.escape(fn), re.escape(iv)), ft, re.S)
    nb = re.search(r"new-instance v\d+, (L[\w$/]+;)", mm.group(1)) if mm else None
    if not nb:
        raise AnchorError("F003_ICON_BUILDER", "ImageVector builder type not found in the icon factory")
    builder = nb.group(1)
    for f in sorted(smali_files(work), key=lambda x: x.name):
        t = read(f)
        for hm in re.finditer(r"\.method public static (?:final )?(\w+)\(%s%s\)V(.*?)\.end method" % (re.escape(builder), re.escape(fn)), t, re.S):
            b = hm.group(2)
            if not (re.search(r"const/4 v3, 0x0", b) and re.search(r"const/high16 v6, 0x40000000\s+# 2\.0f", b)):
                continue
            pb = re.search(r"new-instance v0, (L[\w$/]+;)\s+invoke-direct \{v0\}", b)
            if not pb:
                continue
            for cm_ in re.finditer(r"\.method public static (?:final )?(\w+)\(%sFFF\)V(.*?)\.end method" % re.escape(pb.group(1)), t, re.S):
                if len(re.findall(r"FFZZFF\)V", cm_.group(2))) == 2 and "neg-float" in cm_.group(2):
                    return dict(fcls=fcls, fm=fm, fn=fn, iv=iv, builder=builder, pcls="L" + f.name[:-6] + ";",
                                stroke=hm.group(1), pb=pb.group(1), circle=cm_.group(1))
    raise AnchorError("F003_ICON_PATH_HELPERS", "stroke-path helper and circle helper not found in one class")


def gen_icons(k: dict, unit) -> str:
    cls = "Lcom/motionsalt/saltyflaw/ChannelIcons;"
    return f""".class public final {cls}
.super Ljava/lang/Object;
.implements {k['fn']}

# F-003: own 'channel view' icon (three overlapping circles, same stroke style as the app's icons).
.field private static cache:{k['iv']}
.field private final mode:I

.method private constructor <init>(I)V
    .locals 0
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    iput p1, p0, {cls}->mode:I
    return-void
.end method

.method public static get(){k['iv']}
    .locals 3
    sget-object v0, {cls}->cache:{k['iv']}
    if-nez v0, :done
    new-instance v1, {cls}
    const/4 v2, 0x0
    invoke-direct {{v1, v2}}, {cls}-><init>(I)V
    const-string v2, "ChannelView"
    invoke-static {{v2, v1}}, {k['fcls']}->{k['fm']}(Ljava/lang/String;{k['fn']}){k['iv']}
    move-result-object v0
    sput-object v0, {cls}->cache:{k['iv']}
    :done
    return-object v0
.end method

.method public final invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .locals 4
    iget v0, p0, {cls}->mode:I
    if-nez v0, :inner
    check-cast p1, {k['builder']}
    new-instance v1, {cls}
    const/4 v2, 0x1
    invoke-direct {{v1, v2}}, {cls}-><init>(I)V
    invoke-static {{p1, v1}}, {k['pcls']}->{k['stroke']}({k['builder']}{k['fn']})V
    goto :ret
    :inner
    check-cast p1, {k['pb']}
    const/high16 v1, 0x41100000    # 9.0f
    const/high16 v2, 0x41140000    # 9.25f
    const/high16 v3, 0x40900000    # 4.5f
    invoke-static {{p1, v1, v2, v3}}, {k['pcls']}->{k['circle']}({k['pb']}FFF)V
    const/high16 v1, 0x41700000    # 15.0f
    invoke-static {{p1, v1, v2, v3}}, {k['pcls']}->{k['circle']}({k['pb']}FFF)V
    const/high16 v1, 0x41400000    # 12.0f
    const/high16 v2, 0x416c0000    # 14.75f
    invoke-static {{p1, v1, v2, v3}}, {k['pcls']}->{k['circle']}({k['pb']}FFF)V
    :ret
    sget-object v0, {unit[0]}->{unit[1]}:{unit[0]}
    return-object v0
.end method
"""


def gen_row_click(kit: dict, cbtype: str, unit, work: Path) -> str:
    cls = "Lcom/motionsalt/saltyflaw/ChannelRowClick;"
    ui = "Lcom/motionsalt/saltyflaw/ChannelViewUi;"
    return f""".class public final {cls}
.super Ljava/lang/Object;
.implements {cbtype}
.implements Ljava/lang/Runnable;

# F-003: row tap callback (opens the dropdown) and, as a Runnable, the refresh after a pick.
.field private final state:{kit['ms']}

.method public constructor <init>({kit['ms']})V
    .locals 0
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, {cls}->state:{kit['ms']}
    return-void
.end method

.method public invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .locals 1
    invoke-static {{p0}}, {ui}->showDropdown(Ljava/lang/Runnable;)V
    sget-object v0, {unit[0]}->{unit[1]}:{unit[0]}
    return-object v0
.end method

.method public run()V
    .locals 2
    invoke-static {{}}, Lcom/motionsalt/saltyflaw/ChannelView;->getMode()I
    move-result v0
    invoke-static {{v0}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v0
    iget-object v1, p0, {cls}->state:{kit['ms']}
    invoke-interface {{v1, v0}}, {kit['ms']}->setValue(Ljava/lang/Object;)V
    return-void
.end method
"""


def gen_section(k: dict, unit, iv: str, rowfn: str) -> str:
    k = dict(k, iv=iv, rowfn=rowfn)
    sect = "Lcom/motionsalt/saltyflaw/ChannelSection;"
    ui = "Lcom/motionsalt/saltyflaw/ChannelViewUi;"
    row = "Lcom/motionsalt/saltyflaw/ChannelRowClick;"
    icons = "Lcom/motionsalt/saltyflaw/ChannelIcons;"
    comp = k["comp"]
    return f""".class public final {sect}
.super Ljava/lang/Object;

# F-003: the single "Channel view" row of the Grid & guides popup (value line = active view; tap = dropdown).
.method public static render({comp})V
    .locals 10
    invoke-virtual {{p0}}, {comp}->{k['rem']}()Ljava/lang/Object;
    move-result-object v0
    sget-object v1, {k['ec']}->{k['ef']}:{k['et']}
    if-ne v0, v1, :have
    invoke-static {{}}, Lcom/motionsalt/saltyflaw/ChannelView;->getMode()I
    move-result v2
    invoke-static {{v2}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v2
    invoke-static {{v2}}, {k['sc']}->{k['sm']}(Ljava/lang/Object;){k['st']}
    move-result-object v0
    invoke-virtual {{p0, v0}}, {comp}->{k['upd']}(Ljava/lang/Object;)V
    :have
    check-cast v0, {k['ms']}
    invoke-interface {{v0}}, {k['state']}->getValue()Ljava/lang/Object;
    move-result-object v1
    check-cast v1, Ljava/lang/Integer;
    invoke-virtual {{v1}}, Ljava/lang/Integer;->intValue()I
    move-result v1
    invoke-static {{}}, {icons}->get(){k['iv']}
    move-result-object v2
    const-string v3, "Channel view"
    invoke-static {{v1}}, {ui}->subtitle(I)Ljava/lang/String;
    move-result-object v4
    const/4 v5, 0x0
    new-instance v6, {row}
    invoke-direct {{v6, v0}}, {row}-><init>({k['ms']})V
    move-object v7, p0
    const/4 v8, 0x0
    invoke-static/range {{v2 .. v8}}, {k['rowfn']}
    return-void
.end method
"""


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
    # ---- redraw hook: the loop waits for a "render requested" flag, so a channel change must set it
    loop_cls = "L" + str(f.relative_to(next(p for p in f.parents if p.name.startswith("smali")))).replace(".smali", "") + ";"
    lock, flag = discover_render_flag(work, loop_cls)
    ctor = re.search(r"(\.method public constructor <init>\([^)]*\)V\n.*?)(\n    return-void\n\.end method)", t, re.S)
    if not ctor or "Ljava/lang/Thread;-><init>" not in ctor.group(1):
        raise AnchorError("F003_LOOP_CTOR", f"Thread constructor of {f.name} not found")
    t = t[:ctor.end(1)] + f"\n\n    invoke-static {{p0}}, Lcom/motionsalt/saltyflaw/ChannelRedraw;->attach(Ljava/lang/Thread;)V" + t[ctor.end(1):]
    f.write_text(t, encoding="utf-8")
    out = f.parent / "com/motionsalt/saltyflaw"
    out.mkdir(parents=True, exist_ok=True)
    (out / "ChannelRedraw.smali").write_text(gen_redraw(loop_cls, lock, flag), encoding="utf-8")
    return f.name


def discover_render_flag(work: Path, loop_cls: str):
    """Find (lock field, requested-flag field) of the preview thread by the shape of the app's own requestRender code:
    synchronized(lock) { flag = true; lock.notifyAll() }."""
    c = re.escape(loop_cls)
    pat = re.compile(
        r"iget-object (\w+), (\w+), %s->(\w+):Ljava/lang/Object;\s+monitor-enter \1\s+:try_start_\w+\s+"
        r"iput-boolean (\w+), \2, %s->(\w+):Z\s+iget-object [^\n]*->\3:Ljava/lang/Object;\s+"
        r"invoke-virtual \{[^}]*\}, Ljava/lang/Object;->notifyAll\(\)V" % (c, c))
    from collections import Counter
    cnt = Counter()
    for sf in smali_files(work):
        s = read(sf)
        if loop_cls not in s:
            continue
        for m in pat.finditer(s):
            cnt[(m.group(3), m.group(5))] += 1
    if not cnt:
        raise AnchorError("F003_REDRAW_FLAG", "requestRender shape (synchronized{flag=true; notifyAll}) on the preview thread not found")
    return cnt.most_common(1)[0][0]


def gen_redraw(loop_cls: str, lock: str, flag: str) -> str:
    cls = "Lcom/motionsalt/saltyflaw/ChannelRedraw;"
    return f""".class public final {cls}
.super Ljava/lang/Object;
.implements Ljava/lang/Runnable;

# F-003: wakes the preview render thread after a channel view change (same as the app's own requestRender).
.field private final loop:{loop_cls}

.method private constructor <init>({loop_cls})V
    .locals 0
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, {cls}->loop:{loop_cls}
    return-void
.end method

.method public static attach(Ljava/lang/Thread;)V
    .locals 2
    instance-of v0, p0, {loop_cls}
    if-eqz v0, :done
    check-cast p0, {loop_cls}
    new-instance v0, {cls}
    invoke-direct {{v0, p0}}, {cls}-><init>({loop_cls})V
    invoke-static {{v0}}, Lcom/motionsalt/saltyflaw/ChannelView;->setRedraw(Ljava/lang/Runnable;)V
    :done
    return-void
.end method

.method public run()V
    .locals 3
    iget-object v0, p0, {cls}->loop:{loop_cls}
    iget-object v1, v0, {loop_cls}->{lock}:Ljava/lang/Object;
    monitor-enter v1
    :try_start
    const/4 v2, 0x1
    iput-boolean v2, v0, {loop_cls}->{flag}:Z
    invoke-virtual {{v1}}, Ljava/lang/Object;->notifyAll()V
    :try_end
    .catchall {{:try_start .. :try_end}} :handler
    monitor-exit v1
    return-void
    :handler
    move-exception v0
    monitor-exit v1
    throw v0
.end method
"""


def patch_clear_alpha(work: Path) -> str:
    """Redirect the alpha-carrying glClearColor calls of the preview renderer (see module docstring, item 5)."""
    cands = []
    for f in smali_files(work):
        t = read(f)
        if ".implements Landroid/opengl/GLSurfaceView$Renderer;" in t and "->glClearColor(FFFF)V" in t:
            cands.append(f)
    if len(cands) != 1:
        raise AnchorError("F003_RENDERER_CLASS",
                          f"expected exactly one class implementing GLSurfaceView$Renderer that calls glClearColor, found {len(cands)}")
    f = cands[0]
    t = read(f)
    if "ChannelView;->clearColor" in t:
        raise AnchorError("F003_ALREADY_PATCHED", f"{f.name} already patched for clearColor")
    pat = re.compile(r"invoke-static \{(v\d+|p\d+), (v\d+|p\d+), (v\d+|p\d+), (v\d+|p\d+)\}, Landroid/opengl/GLES20;->glClearColor\(FFFF\)V")
    n = 0

    def sub(m):
        nonlocal n
        if m.group(1) == m.group(4):  # same register for red and alpha: offscreen zero/one clear
            return m.group(0)
        n += 1
        return f"invoke-static {{{m.group(1)}, {m.group(2)}, {m.group(3)}, {m.group(4)}}}, {CV}->clearColor(FFFF)V"

    t2 = pat.sub(sub, t)
    if n < 1:
        raise AnchorError("F003_CLEAR_COLOR", f"no glClearColor(r,g,b,a) with a distinct alpha register in {f.name}")
    f.write_text(t2, encoding="utf-8")
    return f"{f.name}x{n}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True, type=Path)
    ap.add_argument("--repo-root", required=True, type=Path)
    ap.add_argument("--version-name", default="")
    ap.add_argument("--version-code", default="")
    a = ap.parse_args()
    menu = patch_compose_row(a.work_dir)
    loop = patch_preview(a.work_dir)
    clear = patch_clear_alpha(a.work_dir)
    print(json.dumps({"status": "applied_cleanly",
                      "notes": f"menu@{menu} preview-loop@{loop} clear@{clear}"}))


if __name__ == "__main__":
    try:
        main()
    except AnchorError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
