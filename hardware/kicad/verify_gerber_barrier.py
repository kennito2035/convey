"""CONVEY: isolation-barrier check on the PLOTTED fab files (gerbers + drill files).

    python verify_gerber_barrier.py [GERBER_DIR] [--zip FAB_ZIP] [--board BOARD] [--npth-count N]

With no arguments it checks the repository's fab files: the gerbers in ../fab/gerbers (relative to
this script), the 4 unplated mounting holes, and that ../fab/CONVEY_gerbers.zip equals that folder.
Plain Python; KiCad is not needed.

GERBER_DIR   default: ../fab/gerbers relative to this script (hardware/fab/gerbers).
--zip        compare every member of a fab zip with GERBER_DIR by sha256 (and every plot file in
             GERBER_DIR must be in the zip). Default: ../fab/CONVEY_gerbers.zip when GERBER_DIR is
             the default folder; otherwise skipped unless given.
--board      freshness: every plot file must be newer than this board file. Skipped unless given:
             git does not keep file modification times, so in a clone the order of the times says
             nothing about which file was made first.
--npth-count expected number of NPTH holes. Default: 4 (H1 to H4) when GERBER_DIR is the default
             folder; otherwise any number unless given. In every case NO hole (PTH or NPTH, tested
             with its radius) may intersect the band.

Copper layers: asserts %TF.FilePolarity,Positive and no %LPC/%LR/%LM/%LS (the y-extent scan below
is only valid for positive, untransformed, dark-only images), then tests every flash, draw and
region against the band y 60-68 (board frame) with its aperture extent, and proves the scanner sees
copper in a control band y 70-78. Reads files only. Exit code 0 = clean, 1 = any failure.
"""
import io, math, re, sys, os, argparse, hashlib, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
COPPER = ["CONVEY-F_Cu.gtl", "CONVEY-In1_Cu.g1", "CONVEY-In2_Cu.g2", "CONVEY-B_Cu.gbl"]
DRILLS = ("CONVEY-PTH.drl", "CONVEY-NPTH.drl")
PLOT_EXT = (".gtl", ".gbl", ".g1", ".g2", ".gts", ".gbs", ".gtp", ".gbp", ".gto", ".gbo", ".gm1", ".drl", ".gbrjob")

ap = argparse.ArgumentParser(description="CONVEY barrier check on gerbers")
DEFAULT_GDIR = os.path.abspath(os.path.join(HERE, "..", "fab", "gerbers"))
DEFAULT_ZIP = os.path.abspath(os.path.join(HERE, "..", "fab", "CONVEY_gerbers.zip"))
DEFAULT_NPTH = 4           # H1 to H4, unplated
ap.add_argument("gdir", nargs="?", default=DEFAULT_GDIR)
ap.add_argument("--zip", default=None)
ap.add_argument("--board", default=None)
ap.add_argument("--npth-count", type=int, default=None)
A = ap.parse_args()
GDIR = os.path.abspath(A.gdir)
DEFAULT_DIR = os.path.normcase(GDIR) == os.path.normcase(DEFAULT_GDIR)
BOARD = A.board
ZIP = A.zip or (DEFAULT_ZIP if DEFAULT_DIR else None)
NPTH_COUNT = A.npth_count if A.npth_count is not None else (DEFAULT_NPTH if DEFAULT_DIR else None)

BAND = (-68.0, -60.0)      # board y 60..68 in gerber frame (y negated)
CTRL = (-78.0, -70.0)      # control band board y 70..78 - MUST contain copper
EPS = 1e-4

fails = []
def report(ok, what, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {what}" + (f": {detail}" if detail else ""))
    if not ok: fails.append(what)

def parse_freepoly_macros(txt):
    """%AMFreePolyN*  4,1,n,x0,y0,...,xn,yn,$1*%  ->  {name: [(x, y), ...]}"""
    out = {}
    for m in re.finditer(r"%AM(FreePoly\d+)\*([^%]*)%", txt):
        body = m.group(2).replace("\r", "").replace("\n", "").strip().rstrip("*")
        f = body.split(",")
        assert f[0] == "4" and f[-1] == "$1", ("unexpected FreePoly macro", m.group(1), f[:3], f[-1])
        n = int(f[2])
        nums = [float(v) for v in f[3:-1]]
        assert len(nums) == 2 * (n + 1), ("FreePoly point count", m.group(1), n, len(nums))
        out[m.group(1)] = list(zip(nums[0::2], nums[1::2]))
    return out

def parse_apertures(txt):
    FREEPOLY = parse_freepoly_macros(txt)
    aps = {}
    for m in re.finditer(r'%ADD(\d+)([A-Za-z_][\w]*),([^*%]*)\*%', txt):
        dcode, name, params = int(m.group(1)), m.group(2), m.group(3)
        vals = [float(v) for v in params.split("X")]
        if name == "C":
            aps[dcode] = ("C", vals[0] / 2, vals[0] / 2)
        elif name in ("R", "O"):
            aps[dcode] = (name, vals[0] / 2, vals[1] / 2)
        elif name == "RoundRect":
            r = vals[0]
            corners = [(vals[i], vals[i + 1]) for i in range(1, 9, 2)]
            rot = math.radians(vals[9]) if len(vals) > 9 else 0.0
            ca, sa = math.cos(rot), math.sin(rot)
            pts = [(x * ca - y * sa, x * sa + y * ca) for x, y in corners]
            hx = max(abs(p[0]) for p in pts) + r
            hy = max(abs(p[1]) for p in pts) + r
            aps[dcode] = ("RR", hx, hy)
        elif name in FREEPOLY:
            # KiCad custom-shape pad: outline primitive (code 4), rotation is the aperture parameter
            rot = math.radians(vals[0]) if vals else 0.0
            ca, sa = math.cos(rot), math.sin(rot)
            pts = [(x * ca - y * sa, x * sa + y * ca) for x, y in FREEPOLY[name]]
            aps[dcode] = ("RR", max(abs(q[0]) for q in pts), max(abs(q[1]) for q in pts))
        else:
            raise AssertionError(("unknown aperture", name))
    return aps

def arc_extent_y(x0, y0, x1, y1, i, j, cw):
    cx, cy = x0 + i, y0 + j
    r = math.hypot(i, j)
    a0 = math.atan2(y0 - cy, x0 - cx)
    a1 = math.atan2(y1 - cy, x1 - cx)
    if cw:
        if a1 >= a0: a1 -= 2 * math.pi
        sweep = a0 - a1
        angs = [a0 - sweep * t / 64 for t in range(65)]
    else:
        if a1 <= a0: a1 += 2 * math.pi
        sweep = a1 - a0
        angs = [a0 + sweep * t / 64 for t in range(65)]
    ys = [cy + r * math.sin(a) for a in angs]
    return min(ys), max(ys)

def header_ok(txt):
    """The scan is a y-extent test of dark primitives, valid only for a positive image
    with no clear polarity and no mirror/rotate/scale transforms."""
    bad = []
    if "%TF.FilePolarity,Positive*%" not in txt: bad.append("no %TF.FilePolarity,Positive")
    if "%LPC*%" in txt: bad.append("clear polarity %LPC")
    for cmd in ("LR", "LM", "LS"):
        if re.search(r'%' + cmd, txt): bad.append(f"%{cmd} transform")
    return bad

def scan(path, band):
    txt = io.open(path, newline="").read()
    assert "%FSLAX46Y46*%" in txt and "%MOMM*%" in txt, "unexpected format"
    assert "%LPC*%" not in txt, "clear polarity present - checker not valid"
    aps = parse_apertures(txt)
    scale = 1e-6
    cx = cy = 0.0
    cur_ap = None
    interp = 1
    region = False
    region_lo = region_hi = None
    hits = []
    n_flash = n_draw = n_region = 0

    def check(lo_y, hi_y, what):
        if hi_y > band[0] + EPS and lo_y < band[1] - EPS:
            hits.append((what, round(lo_y, 4), round(hi_y, 4)))

    body = re.sub(r'%[^%]*%', '', txt, flags=re.S)
    for cmd in re.split(r'\*\r?\n?', body):
        cmd = cmd.strip()
        if not cmd or cmd.startswith("%") or cmd.startswith("G04"):
            continue
        if cmd in ("G01", "G1"): interp = 1; continue
        if cmd in ("G02", "G2"): interp = 2; continue
        if cmd in ("G03", "G3"): interp = 3; continue
        if cmd in ("G75", "G74"): continue
        if cmd == "G36": region = True; region_lo, region_hi = 1e9, -1e9; n_region += 1; continue
        if cmd == "G37":
            region = False
            if region_lo <= region_hi:
                check(region_lo, region_hi, "region")
            continue
        m = re.fullmatch(r'D(\d+)', cmd)
        if m:
            code = int(m.group(1))
            if code >= 10:
                cur_ap = aps[code]
            continue
        m = re.fullmatch(
            r'(G0?[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])', cmd)
        if not m:
            if cmd in ("M02", "M00"):
                continue
            raise AssertionError(("unparsed", cmd[:40]))
        if m.group(1):
            interp = int(m.group(1)[-1])
        nx = int(m.group(2)) * scale if m.group(2) else cx
        ny = int(m.group(3)) * scale if m.group(3) else cy
        i = int(m.group(4)) * scale if m.group(4) else 0.0
        j = int(m.group(5)) * scale if m.group(5) else 0.0
        op = int(m.group(6))
        if op == 2:
            cx, cy = nx, ny
            if region:
                region_lo = min(region_lo, ny); region_hi = max(region_hi, ny)
            continue
        if op == 3:
            t, hx, hy = cur_ap
            check(ny - hy, ny + hy, f"flash-{t}")
            n_flash += 1
            cx, cy = nx, ny
            continue
        # op == 1: draw
        if region:
            if interp == 1:
                lo, hi = min(cy, ny), max(cy, ny)
            else:
                lo, hi = arc_extent_y(cx, cy, nx, ny, i, j, interp == 2)
            region_lo = min(region_lo, lo); region_hi = max(region_hi, hi)
        else:
            t, hx, hy = cur_ap
            r = max(hx, hy)
            if interp == 1:
                lo, hi = min(cy, ny) - r, max(cy, ny) + r
            else:
                alo, ahi = arc_extent_y(cx, cy, nx, ny, i, j, interp == 2)
                lo, hi = alo - r, ahi + r
            check(lo, hi, "draw")
            n_draw += 1
        cx, cy = nx, ny
    return hits, (n_flash, n_draw, n_region)

def drill_holes(path):
    """Excellon (KiCad, metric, decimal): returns [(x, y, radius, tool)]; slots (G85) as their two
    end points with the tool radius plus the segment between them checked by the caller."""
    txt = io.open(path, newline="").read()
    assert "METRIC" in txt, (path, "drill file is not METRIC")
    head, _, body = txt.partition("\n%")
    tools = {int(t): float(d) for t, d in re.findall(r'^T(\d+)C([\d.]+)', head, flags=re.M)}
    holes, tool = [], None
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith(";"): continue
        m = re.fullmatch(r'T(\d+)', line)
        if m:
            tool = int(m.group(1)); continue
        if line in ("G90", "G05", "M30", "%", "M48"): continue
        if line.startswith(("G00", "M15", "M16", "G01")) or "G00" in line:
            raise AssertionError((path, "routed drill commands are not supported", line))
        m = re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)(?:G85X(-?[\d.]+)Y(-?[\d.]+))?', line)
        if not m:
            raise AssertionError((path, "unparsed drill line", line[:40]))
        assert tool in tools, (path, "hole before a defined tool", line)
        r = tools[tool] / 2
        y0 = float(m.group(2))
        y1 = float(m.group(4)) if m.group(4) else y0
        holes.append((float(m.group(1)), min(y0, y1), max(y0, y1), r, tool))
    return holes, tools

print(f"gerber dir: {GDIR}")
print("\n--- copper layers ---")
print(f"{'layer':22s} {'flash':>6s} {'draw':>6s} {'regn':>5s}  barrier(60-68)  control(70-78)")
for f in COPPER:
    path = os.path.join(GDIR, f)
    if not os.path.exists(path):
        report(False, f"{f} present", "missing"); continue
    hb = header_ok(io.open(path, newline="").read())
    report(not hb, f"{f}: positive polarity, no %LPC/%LR/%LM/%LS", "; ".join(hb))
    if hb: continue
    hits_b, counts = scan(path, BAND)
    hits_c, _ = scan(path, CTRL)
    ok_seen = sum(counts) > 50 and len(hits_c) > 20
    status = "CLEAN" if not hits_b else f"{len(hits_b)} INTRUSIONS"
    for h in hits_b[:6]:
        print("   !!", h)
    print(f"{f:22s} {counts[0]:6d} {counts[1]:6d} {counts[2]:5d}  {status:14s}  {len(hits_c)} hits (checker sees copper OK)")
    report(ok_seen, f"{f}: scanner sees copper (anti-vacuity)", f"{sum(counts)} primitives, {len(hits_c)} in the control band")
    report(not hits_b, f"{f}: no copper in board y 60-68", status)

print("\n--- drill files (holes tested with their radius) ---")
npth_n = None
for drl in DRILLS:
    path = os.path.join(GDIR, drl)
    if not os.path.exists(path):
        report(False, f"{drl} present", "missing"); continue
    holes, tools = drill_holes(path)
    bad = [(x, -y0, round(r * 2, 3)) for (x, y0, y1, r, t) in holes
           if y1 + r > BAND[0] + EPS and y0 - r < BAND[1] - EPS]
    print(f"{drl:22s} holes: {len(holes):4d}  tools: {len(tools)}  {'CLEAN' if not bad else bad[:6]}")
    report(not bad, f"{drl}: no hole (edge, not only centre) intersects board y 60-68",
           f"{len(holes)} holes, {len(bad)} intersect")
    if "NPTH" in drl:
        npth_n = len(holes)
    else:
        report(len(holes) > 100, f"{drl}: PTH holes parsed (anti-vacuity)", f"{len(holes)}")
if NPTH_COUNT is not None and npth_n is not None:
    report(npth_n == NPTH_COUNT, f"NPTH hole count == {NPTH_COUNT}", f"got {npth_n}")

plot_files = sorted(f for f in os.listdir(GDIR) if f.lower().endswith(PLOT_EXT))
if BOARD:
    print("\n--- freshness ---")
    bt = os.path.getmtime(BOARD)
    old = [f for f in plot_files if os.path.getmtime(os.path.join(GDIR, f)) < bt]
    report(not old and bool(plot_files), f"every plot file newer than {os.path.basename(BOARD)}",
           f"{len(plot_files)} files, {len(old)} older than the board {old[:4]}")
else:
    print("\n--- freshness: skipped (pass --board BOARD to check) ---")

if ZIP:
    print("\n--- fab zip vs directory (sha256) ---")
    def h(b): return hashlib.sha256(b).hexdigest()
    with zipfile.ZipFile(ZIP) as z:
        members = [m for m in z.namelist() if not m.endswith("/")]
        diff, absent = [], []
        names = set()
        for m in members:
            base = m.rsplit("/", 1)[-1]
            names.add(base)
            p = os.path.join(GDIR, base)
            if not os.path.exists(p): absent.append(base); continue
            if h(z.read(m)) != h(open(p, "rb").read()): diff.append(base)
    extra = [f for f in plot_files if f not in names]
    report(not diff and not absent and not extra and bool(members),
           f"{os.path.basename(ZIP)}: every member identical to the directory copy",
           f"{len(members)} members, {len(diff)} differ {diff[:4]}, {len(absent)} not in dir {absent[:4]}, "
           f"{len(extra)} dir plot files not in zip {extra[:4]}")

print()
print("BARRIER ON THE PLOTS:", "CLEAN - no copper and no holes in y 60-68 on any layer"
      if not fails else f"*** {len(fails)} FAILURE(S) ***: " + "; ".join(fails))
sys.exit(1 if fails else 0)
