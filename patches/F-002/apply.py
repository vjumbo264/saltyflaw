#!/usr/bin/env python3
"""F-002: marker color via long-press on the marker button.

Pattern-based (no line numbers, no hard-coded obfuscated names except the unobfuscated
anchors listed in patches/ANCHORS.md). Fails loudly with an anchor id when something
cannot be found. Idempotent: refuses to patch twice.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

FID = "F-002"
MARK = "Lcom/motionsalt/saltyflaw/MarkerColors;"
LONGCLICK_CLASS = "com/motionsalt/saltyflaw/MarkerLongClick"


class AnchorError(RuntimeError):
    def __init__(self, anchor: str, message: str) -> None:
        super().__init__(f"[{FID}] Anchor '{anchor}' failed: {message}")


def smali_files(work: Path):
    for d in sorted(work.glob("smali*")):
        yield from d.rglob("*.smali")


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def find_marker_class(work: Path):
    """Marker model = tiny data class: fields (long time, String label), ctors (J) and (JString)."""
    hits = []
    for f in smali_files(work):
        if f.stat().st_size > 12000:
            continue
        t = read(f)
        if ".method public synthetic constructor <init>(J)V" not in t:
            continue
        if ".method public constructor <init>(JLjava/lang/String;)V" not in t:
            continue
        fields = re.findall(r"^\.field public final (\w+):(J|Ljava/lang/String;)$", t, re.M)
        tf = [n for n, ty in fields if ty == "J"]
        if len(tf) != 1 or len(fields) != 2:
            continue
        cls = re.search(r"^\.class .*?(L[\w/$]+;)", t, re.M).group(1)
        hits.append((cls, tf[0], f))
    if len(hits) != 1:
        raise AnchorError("F002_MARKER_CLASS",
                          f"expected exactly one marker data class (time J + label String), found {len(hits)}")
    return hits[0]


def patch_bookmark_helper(work: Path):
    f = next((p for p in smali_files(work) if p.name == "TimelineBookmarkHelper.smali"
              and "playback" in str(p)), None)
    if f is None:
        raise AnchorError("F002_BOOKMARK_HELPER", "com/ryn/keyflaw/playback/TimelineBookmarkHelper.smali not found")
    t = read(f)
    if "MarkerLongClick" in t:
        raise AnchorError("F002_ALREADY_PATCHED", "TimelineBookmarkHelper already patched")
    iface = re.search(r"^\.implements (L[\w/$]+;)$", t, re.M)
    if not iface:
        raise AnchorError("F002_CLICK_INTERFACE", "TimelineBookmarkHelper has no .implements (expected the () -> Unit interface)")
    unit = re.search(r"sget-object v0, (L[\w/$]+;)->(\w+):\1\s+return-object v0\s+\.end method", t)
    if not unit:
        raise AnchorError("F002_UNIT_SINGLETON", "could not find the Unit singleton returned by the click lambda")
    m = re.search(
        r"invoke-static/range \{v0 \.\. v5\}, (L[\w/$]+;)->(\w+)\((L[\w/$]+;)Z(?:Ljava/lang/String;)(L[\w/$]+;)(L[\w/$]+;)I\)(L[\w/$]+;)\s+move-result-object v0",
        t)
    if not m:
        raise AnchorError("F002_CLICKABLE_CALL",
                          "attachClickable no longer ends in the clickable(modifier,enabled,label,role,onClick,mask) call")
    modifier, fn_iface = m.group(3), m.group(5)
    if fn_iface != iface.group(1) or m.group(6) != modifier:
        raise AnchorError("F002_CLICKABLE_CALL", "clickable signature types do not match the click interface/modifier")
    # discover combinedClickable(Modifier, onLongClick, onClick) in the same Compose foundation class
    comb = find_combined_clickable(work, modifier, fn_iface)
    new_call = (
        "sget-object v1, L%s;->INSTANCE:L%s;\n\n"
        "    invoke-static {v0, v1, v4}, %s->%s(%s%s%s)%s"
        % (LONGCLICK_CLASS, LONGCLICK_CLASS, comb[0], comb[1], modifier, fn_iface, fn_iface, modifier)
    )
    t2 = t.replace(m.group(0), new_call + "\n\n    move-result-object v0", 1)
    f.write_text(t2, encoding="utf-8")
    return iface.group(1), unit.group(1), unit.group(2)


def find_combined_clickable(work: Path, modifier: str, fn: str):
    """static (Modifier, onLongClick, onClick) building CombinedClickableElement(onClick, onLongClick, null, true)."""
    pat = re.compile(
        r"\.method public static (\w+)\(%s%s%s\)%s\s+\.locals \d+\s+"
        r"new-instance v0, Landroidx/compose/foundation/CombinedClickableElement;\s+"
        r"const/4 v1, 0x1\s+const/4 v2, 0x0\s+"
        r"invoke-direct \{v0, p2, p1, v2, v1\}, Landroidx/compose/foundation/CombinedClickableElement;-><init>\(%s%sL[\w/$]+;Z\)V"
        % (re.escape(modifier), re.escape(fn), re.escape(fn), re.escape(modifier), re.escape(fn), re.escape(fn)))
    found = []
    for f in (work.glob("smali*/androidx/compose/foundation/*.smali")):
        m = pat.search(read(f))
        if m:
            cls = re.search(r"^\.class .*?(L[\w/$]+;)", read(f), re.M).group(1)
            found.append((cls, m.group(1)))
    if len(found) != 1:
        raise AnchorError("F002_COMBINED_CLICKABLE",
                          f"expected one combinedClickable(modifier,onLongClick,onClick) helper, found {len(found)}")
    return found[0]


def write_longclick_class(work: Path, iface: str, unit_cls: str, unit_field: str) -> None:
    target = work / "smali_classes2" / "com" / "motionsalt" / "saltyflaw" / "MarkerLongClick.smali"
    target.parent.mkdir(parents=True, exist_ok=True)
    c = "L%s;" % LONGCLICK_CLASS
    target.write_text(f""".class public final {c}
.super Ljava/lang/Object;
.source "MarkerLongClick.smali"

.implements {iface}

.field public static final INSTANCE:{c}

.method static constructor <clinit>()V
    .locals 1
    new-instance v0, {c}
    invoke-direct {{v0}}, {c}-><init>()V
    sput-object v0, {c}->INSTANCE:{c}
    return-void
.end method

.method public constructor <init>()V
    .locals 0
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    return-void
.end method

.method public final fzZ6OQ2f()Ljava/lang/Object;
    .locals 1
    invoke-static {{}}, Lcom/motionsalt/saltyflaw/MarkerColorUi;->onLongPress()V
    sget-object v0, {unit_cls}->{unit_field}:{unit_cls}
    return-object v0
.end method
""", encoding="utf-8")


def iface_method_name(work: Path, iface: str) -> str:
    # The click lambda's single abstract method is implemented by TimelineBookmarkHelper.
    name = iface.strip("L;")
    f = next((p for p in smali_files(work) if str(p).endswith(name + ".smali")), None)
    if f is None:
        raise AnchorError("F002_CLICK_INTERFACE", f"interface file for {iface} not found")
    m = re.search(r"\.method public abstract (\w+)\(\)Ljava/lang/Object;", read(f))
    if not m:
        raise AnchorError("F002_CLICK_INTERFACE", f"{iface} has no abstract ()Object method")
    return m.group(1)


def patch_creation_hook(work: Path, marker_cls: str):
    pat = re.compile(
        r"new-instance (v\d+), %s\s+invoke-virtual \{v\d+\}, [^\n]+\(\)J\s+move-result-wide (v\d+)\s+"
        r"invoke-direct \{\1, \2, (v\d+)\}, %s-><init>\(J\)V\s+invoke-virtual \{(v\d+), \1\}, [^\n]+->add\(Ljava/lang/Object;\)Z"
        % (re.escape(marker_cls), re.escape(marker_cls)))
    hits = []
    for f in smali_files(work):
        t = read(f)
        if marker_cls in t:
            for m in pat.finditer(t):
                hits.append((f, t, m))
    if len(hits) != 1:
        raise AnchorError("F002_MARKER_CREATE", f"expected one 'new marker(time) + list.add' site, found {len(hits)}")
    f, t, m = hits[0]
    lo, hi = m.group(2), m.group(3)
    for r in (lo, hi):
        if int(r[1:]) > 14:
            raise AnchorError("F002_MARKER_CREATE", "time registers too high for invoke-static")
    ins = (f"\n\n    invoke-static {{{lo}, {hi}}}, {MARK}->onMarkerCreated(J)V"
           f"\n\n    invoke-static {{}}, Lcom/motionsalt/saltyflaw/MarkerColorUi;->ensureStore()V")
    # ensureStore must run BEFORE onMarkerCreated reads the active color
    ins = (f"\n\n    invoke-static {{}}, Lcom/motionsalt/saltyflaw/MarkerColorUi;->ensureStore()V"
           f"\n\n    invoke-static {{{lo}, {hi}}}, {MARK}->onMarkerCreated(J)V")
    f.write_text(t[:m.end()] + ins + t[m.end():], encoding="utf-8")
    return f.name


def patch_serializer(work: Path, marker_cls: str):
    save_pat = re.compile(
        r'const-string (v\d+), "markers"\s+new-instance (v\d+), L[\w/$]+;\s+invoke-direct \{\2\}, L[\w/$]+;-><init>\(\)V'
        r'.*?:cond_\w+\s+invoke-virtual \{(v\d+), \2, \1\}, (L[\w/$]+;)->(\w+)\(Ljava/lang/Object;Ljava/lang/String;\)V',
        re.S)
    load_pat = re.compile(
        r'(const-string (v\d+), "markers"\s+invoke-virtual \{(v\d+), \2\}, (L[\w/$]+;)->(\w+)\(Ljava/lang/String;\)(L[\w/$]+;)\s+move-result-object \2)')
    hits = []
    for f in smali_files(work):
        t = read(f)
        if '"markers"' in t and marker_cls in t:
            hits.append((f, t))
    if len(hits) != 1:
        raise AnchorError("F002_SERIALIZER", f"expected exactly one project (de)serializer using \"markers\", found {len(hits)}")
    f, t = hits[0]
    sm = save_pat.search(t)
    if not sm:
        raise AnchorError("F002_SAVE_MARKERS", 'could not find the "markers" array put into the project JSON object')
    kreg, jobj, put_cls, put_name = sm.group(1), sm.group(3), sm.group(4), sm.group(5)
    # find the JSON object class's getString(key)->String (returns "" when missing): (String)String, one-arg
    lm = load_pat.search(t)
    if not lm:
        raise AnchorError("F002_LOAD_MARKERS", 'could not find the "markers" array read from the project JSON object')
    jreg_load = lm.group(3)
    json_cls = lm.group(4)
    if json_cls != put_cls:
        raise AnchorError("F002_JSON_CLASS", "save and load use different JSON classes")
    get_str = find_get_string(work, json_cls)
    if int(kreg[1:]) > 14 or int(jobj[1:]) > 14:
        raise AnchorError("F002_SAVE_MARKERS", "registers too high")
    # SAVE: after the put of markers, store markerColors string (null removes the key)
    save_ins = (f'\n\n    const-string {kreg}, "markerColors"\n\n'
                f'    invoke-static {{}}, {MARK}->serialize()Ljava/lang/String;\n\n'
                f'    move-result-object v{int(kreg[1:]) + 1}\n\n'
                f'    invoke-virtual {{{jobj}, v{int(kreg[1:]) + 1}, {kreg}}}, {put_cls}->{put_name}(Ljava/lang/Object;Ljava/lang/String;)V')
    # the scratch register v(kreg+1) must be free: original sets it right after (const-string "volume"/iget)
    t = t[:sm.end()] + save_ins + t[sm.end():]
    lm = load_pat.search(t)  # offsets moved
    lreg = lm.group(2)
    load_ins = (f'const-string {lreg}, "markerColors"\n\n'
                f'    invoke-virtual {{{jreg_load}, {lreg}}}, {json_cls}->{get_str}(Ljava/lang/String;)Ljava/lang/String;\n\n'
                f'    move-result-object {lreg}\n\n'
                f'    invoke-static {{{lreg}}}, {MARK}->deserialize(Ljava/lang/String;)V\n\n    ')
    t = t[:lm.start()] + load_ins + t[lm.start():]
    f.write_text(t, encoding="utf-8")
    return f.name


def find_get_string(work: Path, json_cls: str) -> str:
    name = json_cls.strip("L;")
    f = next((p for p in smali_files(work) if str(p).endswith("/" + name + ".smali") or p.name == name + ".smali"), None)
    if f is None:
        raise AnchorError("F002_JSON_CLASS", f"{json_cls} not found")
    t = read(f)
    m = re.search(r'\.method public final (\w+)\(Ljava/lang/String;\)Ljava/lang/String;\s+\.locals 1\s+const-string v0, ""\s+'
                  r'invoke-virtual \{p0, p1, v0\}, L[\w/$]+;->\w+\(Ljava/lang/String;Ljava/lang/String;\)Ljava/lang/String;', t)
    if not m:
        raise AnchorError("F002_JSON_GET_STRING", f'{json_cls} has no getString(key) that defaults to ""')
    return m.group(1)


def patch_drawing(work: Path, marker_cls: str, time_field: str):
    itm = re.escape(f"{marker_cls}->{time_field}:J")
    iget = r"iget-wide (v\d+), v\d+, " + itm
    a_pat = re.compile(iget + r"\s+long-to-float v\d+, \1\s+const/high16 v\d+, 0x447a0000")
    b_pat = re.compile(iget + r"\s+long-to-float v\d+, \1\s+move/from16 ")
    cands = []
    for f in smali_files(work):
        t = read(f)
        if marker_cls in t and "0x447a0000" in t and a_pat.search(t) and b_pat.search(t):
            cands.append(f)
    if len(cands) != 1:
        raise AnchorError("F002_DRAW_LOOPS", f"expected exactly one timeline class drawing markers (two loops), found {len(cands)}")
    f = cands[0]
    t = read(f)
    sget = re.compile(r"sget-wide (v\d+), (L[\w/$]+;->\w+:J)")
    out_edits = []
    for name, pat in (("F002_DRAW_LOOP_A", a_pat), ("F002_DRAW_LOOP_B", b_pat)):
        ms = list(pat.finditer(t))
        if len(ms) != 1:
            raise AnchorError(name, f"expected exactly one marker-time read matching this loop, found {len(ms)}")
        m = ms[0]
        before = [s for s in sget.finditer(t, 0, m.start())]
        if not before:
            raise AnchorError(name, "no default theme-color sget-wide found before the loop")
        s = before[-1]
        colorreg, field = s.group(1), s.group(2)
        # the color register must be the one used to draw: it is a wide pair vN,vN+1
        cn = int(colorreg[1:])
        tn = int(m.group(1)[1:])
        if cn > 12 or tn > 12:
            raise AnchorError(name, "registers too high for invoke-static (needs < v16)")
        end_iget = t.index("\n", m.start())
        ins = (f"\n\n    sget-wide {colorreg}, {field}\n\n"
               f"    invoke-static {{v{tn}, v{tn+1}, {colorreg}, v{cn+1}}}, {MARK}->colorFor(JJ)J\n\n"
               f"    move-result-wide {colorreg}")
        out_edits.append((end_iget, ins))
    for pos, ins in sorted(out_edits, reverse=True):
        t = t[:pos] + ins + t[pos:]
    f.write_text(t, encoding="utf-8")
    return f.name


def find_marker_lambda(work: Path, marker_cls: str):
    """The synthetic lambda whose switch case constructs a marker via (J)V: returns (class descriptor, int switch field, case index)."""
    hits = []
    ctor = re.compile(r"new-instance (\w+), %s\s+(?:\S[^\n]*\n\s*)*?invoke-direct \{\1, \w+, \w+\}, %s-><init>\(J\)V" % (re.escape(marker_cls), re.escape(marker_cls)))
    for f in smali_files(work):
        t = read(f)
        if ".class public final synthetic" not in t or marker_cls not in t or "packed-switch" not in t:
            continue
        m = re.search(r"\.method public final \w+\(\)Ljava/lang/Object;(.*?)\.end method", t, re.S)
        if not m:
            continue
        body = m.group(1)
        psw = re.search(r"packed-switch (\w+), :(\w+)", body)
        if not psw:
            continue
        ig = list(re.finditer(r"iget %s, \w+, (L[\w/$]+;)->(\w+):I" % psw.group(1), body[:psw.start()]))
        if not ig:
            continue

        class _SW:  # (class, field, table label) in the shape the code below expects
            def group(self, i):
                return {2: ig[-1].group(1), 3: ig[-1].group(2), 4: psw.group(2)}[i]
        sw = _SW()
        tbl = re.search(r":%s\s+\.packed-switch (0x[0-9a-f]+)(.*?)\.end packed-switch" % sw.group(4), body, re.S)
        if not tbl:
            continue
        first = int(tbl.group(1), 16)
        labels = re.findall(r":(\w+)", tbl.group(2))
        for i, lab in enumerate(labels):
            seg = re.search(r"\n    :%s\n(.*?)(?=\n    :pswitch_\w+\n|\Z)" % lab, body, re.S)
            if seg and f"new-instance" in seg.group(1) and f"{marker_cls}-><init>(J)V" in seg.group(1):
                hits.append((sw.group(2), sw.group(3), first + i))
    if len(hits) != 1:
        raise AnchorError("F002_MARKER_LAMBDA",
                          f"expected exactly one lambda switch-case that constructs the marker with (J)V, found {len(hits)}")
    return hits[0]


def patch_mark_button(work: Path, marker_cls: str, iface: str, modifier: str) -> str:
    """Hook the Compose clickable() factories so the real Mark button (whose onClick is the marker lambda, possibly
    wrapped) becomes a click + long-press target. Same idea the app itself uses for its orientation row."""
    lam, field, idx = find_marker_lambda(work, marker_cls)
    comb = find_combined_clickable(work, modifier, iface)
    jlam = lam[1:-1].replace("/", ".")
    patched = []
    method = re.compile(r"(\.method public static (?:final )?(\w+)\(([^)]*)\)%s\n    \.locals (\d+)\n)(.*?)(\.end method)" % re.escape(modifier), re.S)
    for f in work.glob("smali*/androidx/compose/foundation/*.smali"):
        t = read(f)
        if "ClickableElement;" not in t or "MarkerClickHook" in t:
            continue
        out, pos, changed = [], 0, 0
        for m in method.finditer(t):
            body = m.group(5)
            if "new-instance" not in body or "Landroidx/compose/foundation/ClickableElement;" not in body:
                continue
            params = re.findall(r"\[*(?:[ZBSCIJFD]|L[\w/$]+;)", m.group(3))
            idxs = [i for i, p in enumerate(params) if p == iface]
            if len(idxs) != 1 or params[0] != modifier:
                continue
            reg = f"p{idxs[0]}"
            locals_n = max(int(m.group(4)), 3)
            hook = (
                f'    const-string v0, "{jlam}"\n\n    const-string v1, "{field}"\n\n    const/4 v2, 0x{idx:x}\n\n'
                f"    invoke-static {{{reg}, v0, v1, v2}}, Lcom/motionsalt/saltyflaw/MarkerClickHook;->isMarkerClick(Ljava/lang/Object;Ljava/lang/String;Ljava/lang/String;I)Z\n\n"
                f"    move-result v0\n\n    if-eqz v0, :sf_not_marker\n\n"
                f"    sget-object v0, L{LONGCLICK_CLASS};->INSTANCE:L{LONGCLICK_CLASS};\n\n"
                f"    invoke-static {{p0, v0, {reg}}}, {comb[0]}->{comb[1]}({modifier}{iface}{iface}){modifier}\n\n"
                f"    move-result-object p0\n\n    return-object p0\n\n    :sf_not_marker\n"
            )
            head = m.group(1).replace(f".locals {m.group(4)}\n", f".locals {locals_n}\n")
            out.append(t[pos:m.start()])
            out.append(head + hook + body + m.group(6))
            pos = m.end()
            changed += 1
            patched.append(f"{f.stem}.{m.group(2)}")
        if changed:
            out.append(t[pos:])
            f.write_text("".join(out), encoding="utf-8")
    if not patched:
        raise AnchorError("F002_CLICKABLE_FACTORIES", "no clickable(Modifier, ..., onClick) factory with a ClickableElement found")
    return f"lambda={lam}.{field}=={idx} factories={','.join(patched)}"


def verify_reachability(work: Path) -> None:
    """Post-patch checks: the long-press chain is connected end to end, and every class/method the
    glue reaches by reflection still exists (a rename would otherwise fail silently on a phone)."""
    helper = next((f for f in smali_files(work) if f.name == "TimelineBookmarkHelper.smali"
                   and "playback" in str(f)), None)
    if helper is None or "Lcom/motionsalt/saltyflaw/MarkerLongClick;->INSTANCE" not in read(helper):
        raise AnchorError("F002_REACHABLE_HOOK", "attachClickable no longer references MarkerLongClick")
    lc = next((f for f in smali_files(work) if f.name == "MarkerLongClick.smali"), None)
    if lc is None or "MarkerColorUi;->onLongPress()V" not in read(lc):
        raise AnchorError("F002_REACHABLE_STUB", "MarkerLongClick does not call MarkerColorUi.onLongPress")
    checks = [
        ("F002_PICKER_METHOD", "LayerStyleUiHelper.smali",
         ".method private static openColorPickerDialog(Landroid/content/Context;Ljava/lang/String;ILcom/ryn/keyflaw/style/LayerStyleUiHelper$ColorPickListener;)V"),
        ("F002_PICKER_LISTENER", "LayerStyleUiHelper$ColorPickListener.smali",
         ".method public abstract onColorSelected(I)V"),
        ("F002_CURRENT_ACTIVITY", "OrientationManager.smali",
         ".method public static getCurrentActivity()Landroid/app/Activity;"),
    ]
    for anchor, fname, needle in checks:
        f = next((x for x in smali_files(work) if x.name == fname), None)
        if f is None or needle not in read(f):
            raise AnchorError(anchor, f"{fname} missing or no longer contains: {needle}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True, type=Path)
    ap.add_argument("--repo-root", required=True, type=Path)
    ap.add_argument("--version-name", default="")
    ap.add_argument("--version-code", default="")
    a = ap.parse_args()
    work = a.work_dir
    marker_cls, time_field, _ = find_marker_class(work)
    iface, unit_cls, unit_field = patch_bookmark_helper(work)
    modifier_t = re.search(r"invoke-static \{v0, v1, v4\}, [\w/$;]+->\w+\((L[\w/$]+;)", read(next(p for p in smali_files(work) if p.name == "TimelineBookmarkHelper.smali" and "playback" in str(p)))).group(1)
    mark_btn = patch_mark_button(work, marker_cls, iface, modifier_t)
    # generated class implements the same () -> Unit interface under its real method name
    name = iface_method_name(work, iface)
    write_longclick_class(work, iface, unit_cls, unit_field)
    if name != "fzZ6OQ2f":
        p = work / "smali_classes2" / "com" / "motionsalt" / "saltyflaw" / "MarkerLongClick.smali"
        p.write_text(read(p).replace(".method public final fzZ6OQ2f()", f".method public final {name}()"), encoding="utf-8")
    created = patch_creation_hook(work, marker_cls)
    ser = patch_serializer(work, marker_cls)
    draw = patch_drawing(work, marker_cls, time_field)
    verify_reachability(work)
    print(json.dumps({"status": "applied_cleanly",
                      "notes": f"marker={marker_cls} create@{created} serializer@{ser} draw@{draw} markbutton[{mark_btn}]"}))


if __name__ == "__main__":
    try:
        main()
    except AnchorError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
