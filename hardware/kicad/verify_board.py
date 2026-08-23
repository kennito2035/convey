"""CONVEY, full PCB verification.

    python verify_board.py            # report
    python verify_board.py --drc      # also run kicad-cli DRC (slower)

Checks the board the way the schematic audit checks the schematic: structure, connectivity,
the isolation barrier, footprint/3D resolution, and geometry. Prints PASS/FAIL per check and
a summary. Nothing is modified.

RUN IT FROM output/kicad/, kicad-cli must see the board in its own project directory or it
loses fp-lib-table and invents phantom violations.
"""
import os, re, sys, json, math, subprocess, collections

K = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(K, "CONVEY.kicad_pcb")
NET = os.path.join(K, "CONVEY.net")
PRO = os.path.join(K, "CONVEY.kicad_pro")
CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
STOCK_FP = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
MODELS3D = r"C:\Program Files\KiCad\10.0\share\kicad\3dmodels"
GLOBAL_FPT = os.path.join(os.environ.get("APPDATA", ""), "kicad", "10.0", "fp-lib-table")

# ---- expected baseline . Any deviation is a change, not a new normal. ----
# The board grew to 71 x 63 with R=5 rounded corners and added H1-H4, M3 mounting
# holes with a plated 6.4 mm pad and DELIBERATELY no net: two corners land in the HOST
# region and two in the ISOLATED one, so bonding them to ground would let a metal chassis
# short GND_HOST to AVSS and destroy the reinforced barrier.
# Redo baseline (2026-08-17): board 64x63 (x 94.5-158.5), +D7/D8/R58/R59 (POWER/
# STATUS LEDs) -> 137 fps / 95 real nets / 132 models. Pads 507 since the designer's
# Switch of H1-H4 to MountingHole_3.2mm_M3_Pad_Via (+8 netless via-pads per hole).
# 2026-08-23: F1 -> U11 eFuse TPS259631 (+R60-R63, C67, C68), LDO input caps C64/C65, REM1 input
# bulk C66: 137 -> 146 footprints, 95 -> 99 real nets (V_FUSED -> V_IN_D, +U11_EN/OVLO/ILM/DVDT), +1
# unconnected (U11 FLT), pads 507 -> 541 (U11 18 incl. 2 paste/mask apertures, 9 two-pad parts, -F1),
# netted 463 -> 495, models 132 -> 141.
EXP = dict(footprints=146, components=146, real_nets=99, unconnected_nets=29,
           # 28 not 32: H1-H4's pads are TRUE net-0 since the Pad_Via replacement
           # (they used to ride single-node unconnected-(Hx) auto-nets; netless is
           # the stronger form of the no-chassis-bond safety property).
           pads=541, pads_netted=495, copper_layers=4,
           board=(94.5, 42.5, 158.5, 106.5), corner_r=5.0, band=(60.0, 68.0),  # 64x64 (top edge grew 1mm, H1/H2 to y 47.5)
           straddlers={"U2", "U6", "U7"}, models_ok=141,
           no_model={"TP4", "H1", "H2", "H3", "H4"})

results = []
def check(name, ok, detail=""):
    results.append((ok, name, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f", {detail}" if detail else ""))

# ---------------- parsing helpers ----------------
def sexp(text):
    toks = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    stack, cur = [], []
    for t in toks:
        if t == '(': stack.append(cur); cur = []
        elif t == ')':
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            if t.startswith('"'): t = t[1:-1].replace('\\\\', '\\').replace('\\"', '"')
            cur.append(t)
    return cur[0]
def find(n, tag): return [x for x in n if isinstance(x, list) and x and x[0] == tag]
def val(n, tag, d=None):
    f = find(n, tag)
    return (f[0][1] if len(f[0]) > 1 else "") if f else d

def blocks(text, opener):
    i = 0
    while True:
        i = text.find(opener, i)
        if i == -1: return
        d, p, instr, esc = 0, i + 1, False, False
        while p < len(text):
            c = text[p]
            if instr:
                if esc: esc = False
                elif c == "\\": esc = True
                elif c == '"': instr = False
            else:
                if c == '"': instr = True
                elif c == "(": d += 1
                elif c == ")":
                    d -= 1
                    if d == 0: break
            p += 1
        yield text[i:p + 1]
        i = p

raw = open(PCB, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in raw else "\n"
pcb = sexp(raw)
net = sexp(open(NET, encoding="utf-8").read())

# ---------------- 1. file hygiene ----------------
print("\n=== 1. FILE HYGIENE ===")
check("board uses CRLF line endings", NL == "\r\n",
      "Python text mode silently converts these; always read/write with newline=''")
# Was a stub (existence only) until 2026-08-16 - which is exactly why a netlist an hour
# STALER than the schematic sat undetected from Jul 31 to the audit. Compare mtimes.
SCH = os.path.join(K, "CONVEY.kicad_sch")
check("netlist export is not older than the schematic",
      os.path.exists(NET) and os.path.getmtime(NET) >= os.path.getmtime(SCH) - 1.0,
      f"net {os.path.getmtime(NET) - os.path.getmtime(SCH):+.0f} s vs schematic")

# ---------------- 2. structure ----------------
print("\n=== 2. STRUCTURE ===")
fps = list(blocks(raw, NL + "\t(footprint "))
refs = {}
for b in fps:
    r = re.search(r'\(property "Reference" "([^"]*)"', b).group(1)
    refs[r] = b
check(f"footprint count == {EXP['footprints']}", len(fps) == EXP["footprints"], f"got {len(fps)}")
check("no duplicate refdes", len(refs) == len(fps), f"{len(refs)} unique")

comps = {val(c, "ref"): c for c in find(find(net, "components")[0], "comp")}
check(f"netlist components == {EXP['components']}", len(comps) == EXP["components"], f"got {len(comps)}")
check("board refdes == schematic refdes", set(refs) == set(comps),
      f"only-board {sorted(set(refs)-set(comps))} only-sch {sorted(set(comps)-set(refs))}")

lay = find(pcb, "layers")[0]
cu = [l[1] for l in lay if isinstance(l, list) and len(l) > 2 and l[2] == "signal"]
check(f"copper layers == {EXP['copper_layers']}", len(cu) == EXP["copper_layers"], ", ".join(cu))

# ---------------- 3. connectivity ----------------
print("\n=== 3. CONNECTIVITY ===")
board_nets = set(re.findall(r'\(net "([^"]*)"\)', raw))
seg = raw[raw.find("(nets"):]
sch_nets = set(re.findall(r'\(name "([^"]*)"\)', sexp(open(NET, encoding="utf-8").read()) and
                          open(NET, encoding="utf-8").read()[open(NET, encoding="utf-8").read().find("(nets"):]))
real = {n for n in board_nets if not n.startswith("unconnected-")}
unconn = board_nets - real
check(f"real nets on board == {EXP['real_nets']}", len(real) == EXP["real_nets"], f"got {len(real)}")
check(f"unconnected-* auto-nets == {EXP['unconnected_nets']}", len(unconn) == EXP["unconnected_nets"],
      f"got {len(unconn)} (one per no_connect pin, expected, not a defect)")
missing = sch_nets - board_nets
# H1-H4's pads carry NO net on the board ON PURPOSE (chassis must never bond the
# domains) - but since the root-uuid healing  the netlist properly emits their
# no_connect stubs as unconnected-(Hx-Pad1). Those four have no board-side counterpart
# by design; everything else must still match.
missing -= {f"unconnected-(H{i}-Pad1)" for i in (1, 2, 3, 4)}
check("every schematic net present on the board", not missing, f"missing {sorted(missing)[:6]}")

npads = len(re.findall(re.escape(NL) + r"\t\t\(pad ", raw))
# Scope to PAD net entries. A pad sits at 2 tabs and its (net "...") child at 3, whereas a
# zone's (net "...") sits at 2. The unscoped r'\(net "' counted zones too, so adding the
# four plane pours moved this from 459 to 463 and reported a pad change that had not
# happened (pad-level entries stayed at exactly 459 across the edit).
nnet = len(re.findall(re.escape(NL) + r"\t\t\t\(net \"", raw))
check(f"pads == {EXP['pads']}", npads == EXP["pads"], f"got {npads}")
check(f"pads carrying a net == {EXP['pads_netted']}", nnet == EXP["pads_netted"],
      f"got {nnet}; the {npads-nnet} without are F.Paste-only apertures on U3/U4/U11")

# ---------------- 4. board outline ----------------
print("\n=== 4. OUTLINE & GEOMETRY ===")
ex, ey, narc = [], [], 0
for tag in ("gr_line", "gr_arc"):
    for g in blocks(raw, NL + "\t(" + tag):
        if '(layer "Edge.Cuts")' not in g: continue
        if tag == "gr_arc": narc += 1
        for a, b in re.findall(r'\((?:start|mid|end) ([-\d.]+) ([-\d.]+)\)', g):
            ex.append(float(a)); ey.append(float(b))
got_board = (min(ex), min(ey), max(ex), max(ey)) if ex else None
check("Edge.Cuts outline present", bool(ex), f"{len(ex)} points, {narc} arcs (rounded corners)")
check("outline has 4 rounded corners", narc == 4, f"{narc} arcs")
if got_board:
    check(f"outline == {EXP['board']}", all(abs(a-b) < 1e-6 for a, b in zip(got_board, EXP["board"])),
          f"{got_board[2]-got_board[0]:.1f} x {got_board[3]-got_board[1]:.1f} mm")

def fp_geom(blk):
    at = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', blk)
    fx, fy, rot = float(at.group(1)), float(at.group(2)), float(at.group(3) or 0)
    th = math.radians(rot); co, si = math.cos(th), math.sin(th)
    def to_board(dx, dy): return (fx + dx*co + dy*si, fy - dx*si + dy*co)
    cx, cy = [], []
    for tag in ("fp_line", "fp_rect", "fp_poly", "fp_circle", "fp_arc"):
        for g in blocks(blk, NL + "\t\t(" + tag):
            if "CrtYd" not in g: continue
            if tag == "fp_circle":
                # A circle stores (center) and (end) - a point ON the rim. Collecting
                # those two as if they were corners understates the courtyard by the
                # radius on three sides. TP4's is (center 0 0)(end 1.25 0): the real
                # extent is +/-1.25 both ways, not 0..1.25. This read as "no overlap"
                # while KiCad's DRC reported two. Same class as Y1's 13.14 mm.
                cm = re.search(r'\(center ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)', g)
                if cm:
                    ox, oy, ex, ey = (float(cm.group(i)) for i in (1, 2, 3, 4))
                    rad = math.hypot(ex-ox, ey-oy)
                    for dx, dy in ((rad, 0), (-rad, 0), (0, rad), (0, -rad)):
                        p = to_board(ox+dx, oy+dy); cx.append(p[0]); cy.append(p[1])
                    continue
            for a, b in re.findall(r'\((?:start|end|xy|center|mid) ([-\d.]+) ([-\d.]+)\)', g):
                p = to_board(float(a), float(b)); cx.append(p[0]); cy.append(p[1])
    pads = []
    for pd in blocks(blk, NL + "\t\t(pad "):
        m = re.search(r'\(at ([-\d.]+) ([-\d.]+)[^)]*\)\s*\(size ([\d.]+) ([\d.]+)\)', pd)
        if not m: continue
        dx, dy, w, h = (float(m.group(i)) for i in (1, 2, 3, 4))
        sm = re.match(r'\s*\(pad "[^"]*" \w+ (\w+)', pd)
        shape = sm.group(1) if sm else "rect"
        nm = re.search(r'\(net "([^"]*)"\)', pd)
        corners = [to_board(dx-w/2, dy-h/2), to_board(dx+w/2, dy-h/2),
                   to_board(dx-w/2, dy+h/2), to_board(dx+w/2, dy+h/2)]
        xs = [c[0] for c in corners]; ys = [c[1] for c in corners]
        pads.append((nm.group(1) if nm else None, min(xs), min(ys), max(xs), max(ys), shape))
        cx += xs; cy += ys                      # union courtyard with pads
    return (min(cx), min(cy), max(cx), max(cy)), pads

geom = {r: fp_geom(b) for r, b in refs.items()}
bx0, by0, bx1, by1 = EXP["board"]
CR = EXP["corner_r"]

def inside_outline(px, py, clear=0.0):
    """Inside the ROUNDED outline. A bbox test alone would pass a part sitting in a
    corner the arc has cut away."""
    if px < bx0+clear or px > bx1-clear or py < by0+clear or py > by1-clear:
        return False
    for ax, ay in ((bx0+CR, by0+CR), (bx1-CR, by0+CR), (bx0+CR, by1-CR), (bx1-CR, by1-CR)):
        if (px < ax) == (ax == bx0+CR) and (py < ay) == (ay == by0+CR):
            if math.hypot(px-ax, py-ay) > CR - clear:
                return False
    return True

# Exception: J2 is a RIGHT-ANGLE 2x08 header (design change, 2026-08-18).
# Its mating pins overhang the bottom board edge by ~6.9 mm BY DESIGN - the pads and
# all copper stay on the board (drills unchanged at y 100.23/102.77); only the
# courtyard/silk/3D extend past y=106.5. Any OTHER footprint outside is still a defect.
outside = [r for r, (bb, _) in geom.items()
           if r != "J2"
           and not all(inside_outline(px, py) for px, py in
                       ((bb[0], bb[1]), (bb[2], bb[1]), (bb[0], bb[3]), (bb[2], bb[3])))]
check("every footprint inside the rounded outline", not outside,
      f"outside: {outside} (J2 right-angle overhang excepted by design)")

# Copper must clear the board edge by min_copper_edge_clearance, INCLUDING the arcs.
# A circular pad must be tested as a circle: H1-H4's 6.4 mm round pads sit concentric
# with the R=5 corner arc with 1.8 mm to spare, but their bounding-box corners reach
# 3.2*sqrt(2) = 4.53 mm and read as a violation. Same circle-as-box trap as the courtyards.
edge_cu = []
for r, (bb, pads) in geom.items():
    for netname, px0, py0, px1, py1, shape in pads:
        if shape in ("circle", "oval") and abs((px1-px0) - (py1-py0)) < 1e-9:
            ok = inside_outline((px0+px1)/2, (py0+py1)/2, (px1-px0)/2 + 0.5)
        else:
            ok = all(inside_outline(qx, qy, 0.5) for qx, qy in
                     ((px0, py0), (px1, py0), (px0, py1), (px1, py1)))
        if not ok:
            edge_cu.append(r); break
check("no pad within 0.5 mm of the board edge", not edge_cu, f"{sorted(edge_cu)}")

ov = []
items = sorted(geom.items())
# H1-H4 are circular (pad and courtyard) - the same circle-as-box trap as the edge
# check. Since the holes moved 1 mm inboard, C61 and R20 sit inside the hole
# courtyards' BOXES while clearing the CIRCLES by >0.25 mm. Treat holes as circles.
HOLE_R = 3.45  # 6.4 mm pad + 0.25 courtyard margin, radius
def hole_clear(h, other):
    hx = (geom[h][0][0] + geom[h][0][2]) / 2
    hy = (geom[h][0][1] + geom[h][0][3]) / 2
    x0, y0, x1, y1 = other
    nx = min(max(hx, x0), x1); ny = min(max(hy, y0), y1)
    return math.hypot(nx - hx, ny - hy) >= HOLE_R
for i in range(len(items)):
    for j in range(i+1, len(items)):
        ra, rb = items[i][0], items[j][0]
        a, b = items[i][1][0], items[j][1][0]
        if not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]):
            if ra.startswith("H") and ra[1:].isdigit() and hole_clear(ra, b): continue
            if rb.startswith("H") and rb[1:].isdigit() and hole_clear(rb, a): continue
            ov.append((ra, rb))
check("no courtyard overlaps", not ov, f"{len(ov)}: {ov[:6]}")

# ---------------- 5. ISOLATION BARRIER ----------------
print("\n=== 5. ISOLATION BARRIER (the safety-critical check) ===")
zones = list(blocks(raw, NL + "\t(zone"))
kz = [z for z in zones if "ISOLATION_BARRIER" in z]
check("barrier rule area present", len(kz) == 1, f"{len(zones)} zone(s)")
if kz:
    z = kz[0]
    zl = re.search(r'\(layers([^)]*)\)', z)
    zlayers = re.findall(r'"([^"]*)"', zl.group(1)) if zl else []
    check("rule area spans all 4 copper layers", set(zlayers) == set(cu), ", ".join(zlayers))
    for k in ("tracks", "vias", "pads", "copperpour"):
        check(f"keepout: {k} not_allowed", f"({k} not_allowed)" in z)
    zy = [float(b) for _, b in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', z)]
    check(f"band y == {EXP['band']}", (min(zy), max(zy)) == EXP["band"], f"{min(zy)}..{max(zy)}")
    # The rule area must span the FULL board width. It originally spanned exactly the old
    # outline, so growing the board without growing the zone would leave a gap at each end
    # that copper could route around, silently defeating the keep-out.
    zx = [float(a) for a, _ in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', z)]
    check("rule area spans the full board width",
          min(zx) <= bx0 + 1e-6 and max(zx) >= bx1 - 1e-6,
          f"zone x {min(zx)}..{max(zx)} vs board {bx0}..{bx1}")

BAND0, BAND1 = EXP["band"]
HOSTN = {"V3V3_HOST", "GND_HOST", "V_IN", "V_IN_F", "V_IN_D"}
ISON = {"DVDD_3V3", "DGND", "AVDD_5V", "AVDD1_5V", "AVSS", "V_ISO_IN", "VREFP"}
straddle, wrong_side = set(), []
for r, (bb, pads) in geom.items():
    has_h = any(p[0] in HOSTN for p in pads)
    has_i = any(p[0] in ISON for p in pads)
    if has_h and has_i:
        straddle.add(r)
        # NO `continue` here. Until 2026-07-27 straddlers were skipped before the
        # wrong-side test below - exempting the only three parts that can get this
        # wrong. It hid U2 sitting rotated 180 deg, with its isolated output pins in
        # the HOST region and its host input pins in the ISOLATED region.
    for netname, px0, py0, px1, py1, _shape in pads:
        if netname is None: continue
        if netname in HOSTN and py0 > BAND1:
            wrong_side.append((r, netname, "host copper in the ISOLATED region"))
        if netname in ISON and py1 < BAND0:
            wrong_side.append((r, netname, "isolated copper in the HOST region"))
check(f"only {sorted(EXP['straddlers'])} straddle", straddle == EXP["straddlers"], f"got {sorted(straddle)}")
check("no host/isolated copper on the wrong side of the band", not wrong_side,
      "; ".join(f"{a}.{b}: {c}" for a, b, c in wrong_side[:4]))

intrude = []
for r in sorted(straddle):
    _, pads = geom[r]
    # pads are (net, min_x, min_y, max_x, max_y) - the barrier runs in y, so this must
    # compare y (indices 2 and 4). It read x (1 and 3) until 2026-07-27, so `lo`/`hi`
    # were always empty (x is 100..158, never <= 64) and BOTH checks below were dead.
    mid = (BAND0 + BAND1) / 2
    lo = [p[4] for p in pads if p[4] <= mid]     # pads on the host side: innermost edge
    hi = [p[2] for p in pads if p[2] >= mid]     # pads on the isolated side
    assert lo and hi, f"{r}: straddler with no pad on one side, check the parse"
    gap = min(hi) - max(lo)
    ok = gap >= 8.0
    check(f"{r}: pad-to-pad across the barrier >= 8 mm", ok, f"{gap:.3f} mm")
    if max(lo) > BAND0 or min(hi) < BAND1:
        intrude.append((r, round(max(lo)-BAND0, 3), round(BAND1-min(hi), 3)))
check("no straddler pad intrudes into the keep-out band", not intrude,
      "; ".join(f"{r} by {a}/{b} mm" for r, a, b in intrude))

tracks = [t for t in blocks(raw, NL + "\t(segment")]
# KiCad 10 also routes ARC tracks, serialized as top-level "(arc" - a band check that reads
# only segments and vias would pass an arc curving through the barrier. Include the arc's
# (mid ...) point too: an arc can bulge into the band even when both endpoints clear it.
arcs = [a for a in blocks(raw, NL + "\t(arc")]
vias = [v for v in blocks(raw, NL + "\t(via")]
inband = 0
for t in tracks + arcs + vias:
    ys = [float(b) for _, b in re.findall(r'\((?:start|mid|end|at) ([-\d.]+) ([-\d.]+)\)', t)]
    if ys and not (max(ys) <= BAND0 or min(ys) >= BAND1): inband += 1
check("no track, arc or via crosses the band", inband == 0,
      f"{len(tracks)} tracks / {len(arcs)} arcs / {len(vias)} vias on the board, {inband} in the band")

# ---------------- 6. footprint & 3D resolution ----------------
print("\n=== 6. FOOTPRINTS & 3D MODELS ===")
LIBRE = re.compile(r'\(lib \(name "([^"]*)"\) ?\(type "([^"]*)"\) ?\(uri "([^"]*)"\)')
VARS = {"${KICAD10_FOOTPRINT_DIR}": STOCK_FP, "${KICAD10_3DMODEL_DIR}": MODELS3D, "${KIPRJMOD}": K}
def load_tbl(p):
    d = {}
    if os.path.exists(p):
        for n, ty, u in LIBRE.findall(open(p, encoding="utf-8").read()):
            if ty == "Table": continue
            for a, b in VARS.items(): u = u.replace(a, b)
            d[n] = u.replace("/", os.sep)
    return d
proj_t, glob_t = load_tbl(os.path.join(K, "fp-lib-table")), load_tbl(GLOBAL_FPT)
check("project fp-lib-table present", bool(proj_t), f"{len(proj_t)} entry")
check("global fp-lib-table is flattened (no nested Table)", bool(glob_t) and len(glob_t) > 100,
      f"{len(glob_t)} entries")

unres, nomodel = [], []
for r, b in refs.items():
    fp = re.search(r'\(footprint "([^"]*)"', b).group(1)
    lib, name = fp.split(":", 1) if ":" in fp else ("", fp)
    path = None
    for tbl in (proj_t, glob_t):
        if lib in tbl:
            q = os.path.join(tbl[lib], name + ".kicad_mod")
            if os.path.exists(q): path = q; break
    if not path: unres.append((r, fp))
    m = re.search(r'\(model "([^"]*)"', b)
    if not m:
        nomodel.append((r, "no model tag"))
    else:
        mp = m.group(1)
        for a, bb in VARS.items(): mp = mp.replace(a, bb)
        if not os.path.exists(mp.replace("/", os.sep)): nomodel.append((r, "file missing"))
check("every footprint resolves through the lib tables", not unres, f"{unres[:4]}")
check(f"3D models present == {EXP['models_ok']}/{EXP['footprints']}",
      len(refs)-len(nomodel) == EXP["models_ok"] and {r for r,_ in nomodel} == EXP["no_model"],
      f"{len(refs)-len(nomodel)}/{EXP['footprints']}; without: {sorted(r for r,_ in nomodel)} "
      f"(expected {sorted(EXP['no_model'])} - mounting holes and TP4 have none by design)")

# A pad's `at` angle is ABSOLUTE in KiCad's format, not relative to its footprint. A
# script-generated board that puts the rotation only on the footprint leaves every pad
# SHAPE at 0 deg while its CENTRE rotates. That silently overlapped U6/U7's adjacent pads
# and produced 54 DRC errors whose cause went unfound for two sessions. Assert the angle
# is carried on every pad of every rotated footprint.
padrot = []
for r, b in refs.items():
    at = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', b)
    fang = float(at.group(3) or 0)
    if fang % 360 == 0: continue
    for pd in blocks(b, NL + "\t\t(pad "):
        pm = re.search(r'\(at (-?[\d.]+) (-?[\d.]+)(?: (-?[\d.]+))?\)', pd)
        if not pm: continue
        pang = float(pm.group(3)) if pm.group(3) else 0.0
        # Compare MODULO 360. KiCad rewrites the board on exit and normalises a footprint's
        # -90 into 270 on each of its pads - the same physical angle. An exact equality test
        # reported all 38 pads of U6/U7/U2/JP2 as mismatched on a board whose pad geometry was
        # provably byte-identical (0 position/size changes vs the pre-rewrite snapshot), which
        # is a false FAIL on the one check that must stay trustworthy. Fold into [0,180].
        delta = (pang - fang) % 360.0
        if min(delta, 360.0 - delta) > 1e-6:
            num = re.match(r'\s*\(pad "?([^"\s)]+)"?', pd).group(1)
            padrot.append(f"{r}.{num}({pang:g} vs {fang:g})")
check("rotated footprints carry that rotation on every pad", not padrot,
      f"{len(padrot)} mismatched: {padrot[:4]}")

# The blanket "+90 about X for every Y-up STEP" premise was WRONG for half the models:
# +90 hung the REM1 body and all three JST shells BELOW the board (found visually in the
# 3D viewer, 2026-08-16; sign established by kicad-cli render, per the standing rule).
# Assert the per-model rotation that the renders verified, not a uniform value.
# 2026-08-18: ASEM1/ICM corrected +90 -> -90. The +90 EXP was INVERTED from
# the start (it encoded the upside-down state); the library .kicad_mod copies also
# carried +90, so every sync "restored" the flip and this check then blessed it.
# -90 re-verified by zoomed render (lid up, ASEM marking + pin-1 dots visible).
# All four historical "KiCad exit flips" were this loop, not KiCad.
STEP_ROT = {"ASEM1-2.048MHZ.step": -90.0, "ICM-42688-P.step": -90.0,
            "JST_ZH_B2B-ZR_1x02.step": -90.0, "REM1-0512S.step": -90.0}
badrot = []
for r, b in refs.items():
    m = re.search(r'\(model "([^"]*)"[\s\S]{0,400}?\(rotate\s*\(?\s*(?:\(xyz)?([-\d. ]+)\)', b)
    if m and "CONVEY.3dshapes" in m.group(1):
        name = m.group(1).rsplit("/", 1)[-1]
        want = STEP_ROT.get(name)
        rx = float(m.group(2).split()[0])
        if want is None or abs(rx - want) > 1e-6:
            badrot.append((r, name, rx, want))
check("vendor STEP models carry their render-verified X rotation", not badrot, f"{badrot}")

# ---------------- 7. design rules ----------------
print("\n=== 7. DESIGN RULES (JLCPCB standard 4-layer) ===")
pro = json.load(open(PRO, encoding="utf-8"))
rl = pro["board"]["design_settings"]["rules"]
for k, lim, cmp_ in (("min_clearance", 0.127, "eq"), ("min_track_width", 0.127, "eq"),
                     ("min_through_hole_diameter", 0.3, "ge"), ("min_via_annular_width", 0.13, "ge")):
    v = rl.get(k)
    ok = abs(v - lim) < 1e-9 if cmp_ == "eq" else v >= lim
    check(f"{k} {'==' if cmp_=='eq' else '>='} {lim}", ok, f"{v}")
names = {c["name"] for c in pro["net_settings"]["classes"]}
check("net classes Default/Fine/Power exist", {"Default", "Fine", "Power"} <= names, ", ".join(sorted(names)))

# ---------------- 7b. TRACK WIDTH CONVENTION  ----------------
# Loads: ADS1299 IAVDD 7.14 mA / IDVDD 1 mA (SBAS499C p.11), ISO776x <= 7 mA/side, ASEM <= 7 mA,
# REM1 input <= ~0.3 A worst incl. overhead. IPC-2221 ext 1 oz @ +10 C: 0.127 mm = 0.53 A,
# 0.20 = 0.74 A, 0.30 = 1.0 A, 0.45 = 1.34 A -> no net on this board is ampacity-limited; the
# convention exists for robustness (etch yield, nicks, mask registration) and supply impedance.
print("\n=== 7b. TRACK WIDTH CONVENTION ===")
W_POWER = {"V_IN", "V_IN_D", "V_IN_F", "V_ISO_IN", "AVDD_5V", "AVDD1_5V", "DVDD_3V3", "V3V3_HOST"}
W_GROUND = {"AVSS", "DGND", "GND_HOST"}
W_ANALOG_X = {"SRB1", "SRB2", "U3_FB", "U4_FB", "U3_NRSS", "U4_NRSS", "U10_CT", "Net-(D7-A)", "Net-(D8-A)", "PWR_GOOD",
              "U11_EN", "U11_OVLO", "U11_ILM", "U11_DVDT"}   # eFuse set-point nodes (UVLO/OVLO divider, RILM, CdVdt)
def w_class(n):
    if n in W_POWER: return "POWER"
    if n in W_GROUND: return "GROUND"
    if n.startswith("ELEC_") or n in ("BIAS_ELEC", "SRB1_ELEC", "SRB2_ELEC"): return "ELECTRODE"
    if n.startswith("IN") and n[2:].rstrip("PN").isdigit(): return "INX"
    if n.startswith("VCAP") or n.startswith("VREF") or n.startswith("BIAS") or n in W_ANALOG_X: return "ANALOG"
    return "DIGITAL"
# target / hard floor / neck floor (within NECK_R of a fine-pitch pad of the same net)
W_RULE = {"POWER": (0.45, 0.25, 0.127), "GROUND": (0.20, 0.20, 0.20), "ELECTRODE": (0.20, 0.20, 0.15),
          "ANALOG": (0.20, 0.20, 0.15), "INX": (0.127, 0.127, 0.127), "DIGITAL": (0.15, 0.127, 0.127)}
NECK_R = 3.0          # mm from a fine-pitch pad within which the neck floor applies (TVS/LGA/TQFP escapes)
SENSE_R = 4.0         # mm from R53.1 / R55.1 (LDO feedback taps on AVDD/DVDD): ANALOG rules apply
netname = {int(i): n for i, n in re.findall(r'\(net (\d+) "([^"]*)"\)', raw)}
W_segs = []
for t in tracks:
    m = re.search(r'\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)\s*\(width ([\d.]+)\)\s*\(layer "([^"]+)"\)', t)
    n = re.search(r'\(net "([^"]*)"\)', t)
    if not m or not n: continue
    x1, y1, x2, y2, w = (float(m.group(i)) for i in range(1, 6))
    if math.hypot(x2 - x1, y2 - y1) < 0.003: continue
    W_segs.append((n.group(1), m.group(6), x1, y1, x2, y2, w))
assert W_segs, "no segments parsed for the width check"
W_pads = []                      # (net, cx, cy, mindim)
for r, (bb, pl) in geom.items():
    for (pn, x0, y0, x1, y1, shape) in pl:
        if pn: W_pads.append((pn, (x0 + x1) / 2, (y0 + y1) / 2, min(x1 - x0, y1 - y0), r))
W_vias = []
for v in vias:
    a = re.search(r'\(at ([-\d.]+) ([-\d.]+)\)', v); n = re.search(r'\(net "([^"]*)"\)', v)
    if a and n: W_vias.append((n.group(1), float(a.group(1)), float(a.group(2))))
sense_pts = [(px, py) for (pn, px, py, md, r) in W_pads if r in ("R53", "R55") and pn in W_POWER]
def w_near_fine(net, x, y, target):
    return any(pn == net and md < target + 0.15 and math.hypot(px - x, py - y) <= NECK_R for (pn, px, py, md, r) in W_pads)
def w_near_sense(x, y):
    return any(math.hypot(px - x, py - y) <= SENSE_R for (px, py) in sense_pts)
below_board = [s for s in W_segs if s[6] < 0.127 - 1e-6]
check("no track narrower than the 0.127 mm board minimum", not below_board, f"{len(below_board)} segments")
viol = collections.defaultdict(list); subtarget = collections.Counter()
for (net, layer, x1, y1, x2, y2, w) in W_segs:
    cls = w_class(net)
    if cls == "POWER" and (w_near_sense(x1, y1) or w_near_sense(x2, y2)): cls = "ANALOG"
    target, floor, neck = W_RULE[cls]
    if w < target - 1e-6:
        subtarget[cls] += 1
        need = neck if (w_near_fine(net, x1, y1, target) or w_near_fine(net, x2, y2, target)) else floor
        if w < need - 1e-6: viol[cls].append(f"{net} {layer} {w:.3f}<{need} at ({x1:.2f},{y1:.2f})")
for cls in ("POWER", "GROUND", "ELECTRODE", "ANALOG", "INX", "DIGITAL"):
    t, f, nk = W_RULE[cls]
    check(f"{cls}: every segment >= {f} (neck >= {nk} within {NECK_R} mm of a fine pad); target {t}",
          not viol[cls], f"{len(viol[cls])} violations {viol[cls][:3]}" if viol[cls] else f"{subtarget[cls]} below target (all within rule)")
# width steps: allowed only at a pad/via, or as a neck within NECK_R of a fine pad / via
W_nodes = collections.defaultdict(set)
for i, s in enumerate(W_segs):
    for (x, y) in ((s[2], s[3]), (s[4], s[5])):
        W_nodes[(s[0], s[1], round(x, 2), round(y, 2))].add(i)
def w_on_pad_or_via(net, x, y):
    if any(pn == net and math.hypot(px - x, py - y) <= md / 2 + 0.05 for (pn, px, py, md, r) in W_pads): return True
    return any(vn == net and math.hypot(vx - x, vy - y) <= 0.02 for (vn, vx, vy) in W_vias)
steps = []
for (net, layer, x, y), idx in W_nodes.items():
    ws = {round(W_segs[i][6], 3) for i in idx}
    if len(ws) < 2 or w_on_pad_or_via(net, x, y): continue
    wide = max(ws)
    if w_near_fine(net, x, y, wide) or any(vn == net and math.hypot(vx - x, vy - y) <= NECK_R for (vn, vx, vy) in W_vias): continue
    steps.append(f"{net} {layer} {sorted(ws)} at ({x},{y})")
check("no mid-trace width step outside a neck zone (steps only at pads/vias)", not steps, f"{len(steps)}: {steps[:4]}")
pw = [s for s in W_segs if s[0] in W_POWER]
check("POWER nets: narrowest segment >= 0.25 outside LGA/sense exceptions",
      all(s[6] >= 0.25 - 1e-6 or w_near_fine(s[0], s[2], s[3], 0.45) or w_near_fine(s[0], s[4], s[5], 0.45) or w_near_sense(s[2], s[3]) or w_near_sense(s[4], s[5]) for s in pw),
      "; ".join(f"{n}:{min(s[6] for s in pw if s[0]==n):.3f}" for n in sorted(W_POWER)))

# ---------------- 8. DRC ----------------
if "--drc" in sys.argv:
    print("\n=== 8. DRC (kicad-cli, run in the project directory) ===")
    out = os.path.join(K, "drc_report.json")
    subprocess.run([CLI, "pcb", "drc", "--format", "json", "--output", out, PCB],
                   capture_output=True, cwd=K)
    j = json.load(open(out, encoding="utf-8"))
    c = collections.Counter((v["type"], v["severity"]) for v in j["violations"])
    err = sum(n for (t, s), n in c.items() if s == "error")
    warn = sum(n for (t, s), n in c.items() if s == "warning")
    for (t, s), n in c.most_common(): print(f"      {n:>4}  {t}  [{s}]")
    known = c.get(("shorting_items", "error"), 0) + c.get(("solder_mask_bridge", "error"), 0)
    check("no DRC errors at all", err == 0, f"{err} errors")
    # Was 54 (27+27) until 2026-07-27: rotated footprints had the angle on the footprint but
    # not on their pads, so pad shapes stayed at 0 deg while centres rotated, overlapping
    # U6/U7's adjacent pads by 0.405 mm. Fixed by writing the angle into all 69 rotated pads.
    check("no shorting_items / solder_mask_bridge", known == 0, f"{known}")
    check("no lib_footprint_mismatch", c.get(("lib_footprint_mismatch", "warning"), 0) == 0,
          f"{c.get(('lib_footprint_mismatch','warning'),0)}, these tracked the same pad-angle defect")
    print(f"      unconnected items: {len(j.get('unconnected_items', []))} (expected until routed)")
else:
    print("\n=== 8. DRC, skipped (pass --drc) ===")

# ---------------- summary ----------------
fails = [(n, d) for ok, n, d in results if not ok]
print("\n" + "=" * 72)
print(f"  {len(results)-len(fails)} passed, {len(fails)} failed, of {len(results)} checks")
for n, d in fails: print(f"    FAIL  {n}" + (f", {d}" if d else ""))
print("=" * 72)
sys.exit(1 if fails else 0)
