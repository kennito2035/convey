import io, math, re, sys, os

GDIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fab", "gerbers")
COPPER = ["CONVEY-F_Cu.gtl", "CONVEY-In1_Cu.g1", "CONVEY-In2_Cu.g2", "CONVEY-B_Cu.gbl"]

BAND = (-68.0, -60.0)      # board y 60..68 in gerber frame (y negated)
CTRL = (-78.0, -70.0)      # control band board y 70..78 - MUST contain copper
EPS = 1e-4

def parse_apertures(txt):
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

print(f"{'layer':22s} {'flash':>6s} {'draw':>6s} {'regn':>5s}  barrier(60-68)  control(70-78)")
allok = True
for f in COPPER:
    path = os.path.join(GDIR, f)
    hits_b, counts = scan(path, BAND)
    hits_c, _ = scan(path, CTRL)
    assert sum(counts) > 50, (f, counts, "parser saw too little - not evidence")
    assert len(hits_c) > 20, (f, len(hits_c), "control band empty - checker is blind")
    status = "CLEAN" if not hits_b else f"{len(hits_b)} INTRUSIONS"
    if hits_b:
        allok = False
        for h in hits_b[:6]:
            print("   !!", h)
    print(f"{f:22s} {counts[0]:6d} {counts[1]:6d} {counts[2]:5d}  {status:14s}  {len(hits_c)} hits (checker sees copper OK)")

drl_ok = True
for drl in ("CONVEY-PTH.drl", "CONVEY-NPTH.drl"):
    txt = io.open(os.path.join(GDIR, drl), newline="").read()
    n = 0; bad = []
    for m in re.finditer(r'X(-?[\d.]+)Y(-?[\d.]+)', txt):
        n += 1
        y = float(m.group(2))
        if BAND[0] + EPS < y < BAND[1] - EPS:
            bad.append((m.group(1), m.group(2)))
    print(f"{drl:22s} holes: {n:4d}  {'CLEAN' if not bad else bad}")
    if bad: drl_ok = False
    if drl.endswith("PTH.drl") and "NPTH" not in drl:
        assert n > 100, (drl, n)

print()
print("BARRIER ON THE PLOTS:", "CLEAN - no copper and no holes in y 60-68 on any layer"
      if (allok and drl_ok) else "*** VIOLATIONS FOUND ***")
assert allok and drl_ok
