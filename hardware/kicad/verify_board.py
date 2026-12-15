"""CONVEY: full PCB verification.

    python verify_board.py                          # quick report (no kicad-cli)
    python verify_board.py --drc                    # also run kicad-cli DRC (slower)
    python verify_board.py --gate                   # the gate: DRC + ERC + every check
    python verify_board.py --gate --project-dir D   # the same on a copy of the project in D

Run it with KiCad's Python ("C:/Program Files/KiCad/10.0/bin/python.exe" on a default Windows
install): section 9 (keepouts and zone fill) needs pcbnew and FAILS visibly without it. Sections 1
to 7 are plain text parsing. It expects the repository layout: the KiCad project beside this script
(hardware/kicad) and the BOM and placement file in ../fab (hardware/fab).

Checks the board: structure, connectivity, the isolation barrier, footprint/3D resolution,
geometry, design rules, the plane layers, DRC, ERC, keepouts and zone fill. Prints PASS/FAIL per
check and a summary. Nothing in the project is modified. DRC and ERC reports go to a temporary
folder (printed); the only file this script writes into the project directory is drc_report.json,
a copy of the DRC report kept beside the board, and only when DRC runs on the project beside this
script (kicad-cli itself creates or refreshes CONVEY.kicad_prl, KiCad's local project settings
file, in the same folder). Exit code 0 = every check passed, 1 = any FAIL.

--project-dir D points every path (board, schematic, netlist, project file, lib tables,
${KIPRJMOD}) and the kicad-cli working directory at D. D must hold a project named CONVEY
(CONVEY.kicad_pro/.kicad_pcb/.kicad_sch/.net, fp-lib-table, sym-lib-table). kicad-cli must see
the board in its own project directory or it loses fp-lib-table and invents phantom violations.
A copy also needs the CONVEY.3dshapes folder beside the board: the part STEP models resolve
through ${KIPRJMOD}, so without that folder the section 6 model checks fail. The BOM and
placement checks run when D/../fab holds both files (for the project beside this script, a
missing file is a FAIL).

KiCad locations. The defaults are those of a KiCad 10.0 install on Windows; on other systems set
these environment variables:
    KICAD_CLI              the kicad-cli executable (otherwise kicad-cli is also looked up on PATH)
    KICAD10_FOOTPRINT_DIR  the stock footprint libraries
    KICAD10_3DMODEL_DIR    the stock 3D models
    KICAD_CONFIG_HOME      the KiCad user configuration folder that holds 10.0/fp-lib-table
"""
import os, re, sys, json, math, subprocess, collections, argparse, tempfile, shutil, fnmatch

HERE = os.path.dirname(os.path.abspath(__file__))
_ap = argparse.ArgumentParser(description="CONVEY board verification gate")
_ap.add_argument("--project-dir", default=HERE,
                 help="project directory to verify (default: this script's directory); a copy also needs the CONVEY.3dshapes folder")
_ap.add_argument("--drc", action="store_true", help="run kicad-cli DRC (section 8)")
_ap.add_argument("--erc", action="store_true", help="run kicad-cli ERC (section 8b)")
_ap.add_argument("--gate", action="store_true", help="gate mode: implies --drc and --erc; both must run")
ARGS = _ap.parse_args()
RUN_DRC = ARGS.drc or ARGS.gate
RUN_ERC = ARGS.erc or ARGS.gate

K = os.path.abspath(ARGS.project_dir)
IN_PLACE = os.path.normcase(os.path.realpath(K)) == os.path.normcase(os.path.realpath(HERE))
PCB = os.path.join(K, "CONVEY.kicad_pcb")
NET = os.path.join(K, "CONVEY.net")
PRO = os.path.join(K, "CONVEY.kicad_pro")
SCH = os.path.join(K, "CONVEY.kicad_sch")
for _p in (PCB, NET, PRO, SCH):
    if not os.path.exists(_p):
        sys.exit(f"verify_board: {_p} not found (project dir {K} must hold the CONVEY project)")
# KiCad locations: the defaults of a KiCad 10.0 install on Windows, each overridable from the
# environment (see the docstring).
KICAD_WIN = r"C:\Program Files\KiCad\10.0"
_cli_default = os.path.join(KICAD_WIN, "bin", "kicad-cli.exe")
CLI = (os.environ.get("KICAD_CLI")
       or (_cli_default if os.path.exists(_cli_default) else None)
       or shutil.which("kicad-cli") or _cli_default)
STOCK_FP = os.environ.get("KICAD10_FOOTPRINT_DIR") or os.path.join(KICAD_WIN, "share", "kicad", "footprints")
MODELS3D = os.environ.get("KICAD10_3DMODEL_DIR") or os.path.join(KICAD_WIN, "share", "kicad", "3dmodels")
def _kicad_config_home():
    if os.environ.get("KICAD_CONFIG_HOME"): return os.environ["KICAD_CONFIG_HOME"]
    if os.name == "nt": return os.path.join(os.environ.get("APPDATA", ""), "kicad")
    if sys.platform == "darwin": return os.path.expanduser("~/Library/Preferences/kicad")
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "kicad")
GLOBAL_FPT = os.path.join(_kicad_config_home(), "10.0", "fp-lib-table")

# ---- expected baseline. Any deviation is a change, not a new normal. ----
# Board 64 x 64 mm (x 94.5-158.5, y 42.5-106.5) with R=5 rounded corners. H1-H4 are unplated M3
# mounting holes with no copper and DELIBERATELY no net: two corners land in the HOST region and
# two in the ISOLATED one, so a plated or netted hole would let a metal chassis or metal hardware
# bridge GND_HOST and AVSS across the isolation barrier.
# Counts: 159 footprints (156 netlist parts plus 3 board-only fiducials), 100 real nets, 29
# unconnected-* auto-nets (one per no_connect pin), 528 pads of which 515 carry a net, 150
# footprints with a 3D model.
EXP = dict(footprints=159, components=156, real_nets=100, unconnected_nets=29,
           # H1-H4's pads are TRUE net-0 on the board (not single-node unconnected-(Hx) auto-nets):
           # netless is the stronger form of the no-chassis-bond safety property.
           pads=528, pads_netted=515, copper_layers=4,
           board=(94.5, 42.5, 158.5, 106.5), corner_r=5.0, band=(60.0, 68.0),  # 64 x 64 mm
           straddlers={"U2", "U6", "U7"}, models_ok=150,
           # mounting holes, test pad, solder jumper and fiducials are copper only
           no_model={"TP4", "H1", "H2", "H3", "H4", "JP3", "FID1", "FID2", "FID3"},
           # footprints that exist on the board only (attr board_only), not in the netlist
           board_only={"FID1", "FID2", "FID3"},
           # part STEP models from CONVEY.3dshapes whose X rotation section 6 checks (J3 and J4
           # JST ZH, U2 IMB0105S12, U8 ICM-42688-P, Y1 ASEM1). Anti-vacuity for the rotation check.
           vendor_models=5,
           # DRC warnings accepted as cosmetic (silkscreen only), by type, with --severity-all
           # --all-track-errors. ANY other warning type, or another count, is a FAIL.
           drc_warnings={"silk_overlap": 47, "text_height": 18, "silk_edge_clearance": 8},
           # mounting-hole footprints (library MountingHole:*) on the board
           mounting_holes={"H1", "H2", "H3", "H4"},
           # radius around each mounting-hole centre that must hold NO copper of any kind
           hole_keepout_r=4.0,
           # True (all mounting holes) or a set of refs (per hole) turns section 9b on: the hole
           # pads must be NPTH with no copper AND nothing may sit within hole_keepout_r.
           npth_holes=True,
           # rule areas (keepouts) on the board, board-level plus footprint-level: the barrier
           # plus one copper keepout per mounting hole
           rule_areas=5,
           # parts that are on the board but NOT fitted: attr dnp on the footprint, dnp
           # property in the netlist, absent from the BOM and from the placement file.
           unfitted={"C45", "C71", "C72", "C73", "C74", "R66"},
           # netlist parts that are never in the BOM besides the unfitted ones (bare holes,
           # the solder jumper, the test pad).
           not_in_bom={"H1", "H2", "H3", "H4", "JP3", "TP4"},
           # the plane layers carry no tracks. In1.Cu must hold ZERO track segments.
           # in2_tracks is the accepted list for In2.Cu: net -> length ceiling in mm. Empty: no
           # track on In2.Cu is accepted.
           in2_tracks={},
           # the revision in the board title block. Every gerber and the job file carry it, so
           # it must equal the revision being ordered.
           rev="53",
           # BOM parts that are soldered by hand and therefore NOT in the placement file.
           hand_solder={"J1", "J2", "J3", "J4", "J5", "JP2", "U2"},
           # The only copper zones of the board: (net, layer). Each must fill as ONE piece.
           plane_zones={("GND_HOST", "In1.Cu"), ("AVSS", "In1.Cu"), ("V3V3_HOST", "In2.Cu"), ("DGND", "In2.Cu")},
           # Filled area of each plane in mm2 (design values of this board) and the tolerance. Islands
           # are removed on fill, so a shrunk outline or a cut-off region would still be ONE piece: the
           # area pins it.
           plane_area={"AVSS In1.Cu": 2102.19, "GND_HOST In1.Cu": 842.21, "DGND In2.Cu": 2074.55, "V3V3_HOST In2.Cu": 828.80},
           plane_area_tol=0.5)

# DRC rule_severities keys that must be "error" in CONVEY.kicad_pro. With STRICT_SEVERITIES True
# (the setting for this design) a key still at "warning" is a FAIL; with False it prints as a WARN
# line instead. Any MUST_ERROR key that is "ignore" or absent FAILs in both modes.
MUST_ERROR = ["clearance", "shorting_items", "unconnected_items",
              "track_dangling", "via_dangling", "isolated_copper", "hole_to_hole", "holes_co_located",
              "copper_sliver", "silk_over_copper", "padstack", "missing_footprint", "extra_footprint",
              "duplicate_footprints"]
STRICT_SEVERITIES = True

# Width classes (section 7b) and the Power net class (section 7) share this set.
W_POWER = {"V_IN", "V_IN_D", "V_IN_F", "V_ISO_IN", "AVDD_5V", "AVDD1_5V", "DVDD_3V3", "V3V3_HOST"}

results = []
warns = []
def check(name, ok, detail=""):
    results.append((ok, name, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f", {detail}" if detail else ""))
def note(tag, name, detail=""):
    """Informational line (WARN or SKIP). Not a check: it does not change the pass/fail count."""
    warns.append((tag, name, detail))
    print(f"  [{tag}] {name}" + (f": {detail}" if detail else ""))

print(f"project: {K}  ({'the project beside this script' if IN_PLACE else 'a copy given with --project-dir'})")
print(f"mode: {'GATE (DRC + ERC)' if ARGS.gate else ('DRC' if RUN_DRC else 'QUICK (no kicad-cli)')}"
      f"{' + ERC' if (RUN_ERC and not ARGS.gate) else ''}")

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
net_text = open(NET, encoding="utf-8").read()
net = sexp(net_text)

# ---------------- 1. file hygiene ----------------
print("\n=== 1. FILE HYGIENE ===")
check("board uses CRLF line endings", NL == "\r\n",
      "Python text mode silently converts these; always read/write with newline=''")
# The netlist check compares modification times: an existence test alone would pass a netlist
# exported before the last schematic edit.
_rev = re.search(r'\(title_block\b[\s\S]{0,400}?\(rev "([^"]*)"\)', raw[:20000])
check(f"board title block revision == {EXP['rev']} (plots and job file carry it)", bool(_rev) and _rev.group(1) == EXP["rev"],
      f"got {_rev.group(1) if _rev else 'no title block revision'}")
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
fpid = {r: re.search(r'\(footprint "([^"]*)"', b).group(1) for r, b in refs.items()}
MHOLES = {r for r, f in fpid.items() if f.startswith("MountingHole:")}

comps = {val(c, "ref"): c for c in find(find(net, "components")[0], "comp")}
check(f"netlist components == {EXP['components']}", len(comps) == EXP["components"], f"got {len(comps)}")
# Board-only footprints (fiducials) must carry attr board_only and be exactly EXP["board_only"].
BOARD_ONLY = {r for r, b in refs.items() if any("(attr" in ln and "board_only" in ln for ln in b.splitlines())}
check(f"board-only footprints == {sorted(EXP['board_only'])}", BOARD_ONLY == EXP["board_only"], f"got {sorted(BOARD_ONLY)}")
check("board refdes == schematic refdes (board-only footprints excepted)", set(refs) - BOARD_ONLY == set(comps),
      f"only-board {sorted(set(refs)-BOARD_ONLY-set(comps))} only-sch {sorted(set(comps)-set(refs))}")
# Unfitted parts. The footprint must carry attr dnp, the netlist the dnp property, and the part
# must be absent from the BOM and from the placement file (checked where the fab folder exists
# beside the project: always for the project beside this script).
DNP_BOARD = {r for r, b in refs.items() if re.search(r'\(attr\b[^()]*\bdnp\b', b)}
check(f"unfitted parts on the board (attr dnp) == {sorted(EXP['unfitted'])}", DNP_BOARD == EXP["unfitted"],
      f"got {sorted(DNP_BOARD)}")
DNP_NET = {r for r, c in comps.items() if any(val(p, "name") == "dnp" for p in find(c, "property"))}
check("unfitted parts in the netlist (dnp property) == the same set", DNP_NET == EXP["unfitted"],
      f"got {sorted(DNP_NET)}")
# Unfitted parts get NO solder paste. A footprint-level paste margin of -0.5 mm or less closes the
# 0.56 x 0.62 mm openings of the 0402 pads (removing F.Paste from the pads would raise
# library-mismatch warnings). Section 9 also checks the opening as pcbnew resolves it.
def _paste_off(b):
    m = re.search(r'\n\t\t\(solder_paste_margin (-?[0-9.]+)\)', b)
    return bool(m) and float(m.group(1)) <= -0.5
paste_on = sorted(r for r in EXP["unfitted"] if r in refs and not _paste_off(refs[r]))
paste_off_fitted = sorted(r for r, b in refs.items() if r not in EXP["unfitted"] and re.search(r'\n\t\t\(solder_paste_margin -', b))
check("unfitted parts carry no solder paste (footprint paste margin <= -0.5 mm), and only they do",
      not paste_on and not paste_off_fitted, f"unfitted with paste {paste_on}; fitted with a negative footprint paste margin {paste_off_fitted}")
FAB = os.path.normpath(os.path.join(K, "..", "fab"))
BOM_F, CPL_F = os.path.join(FAB, "CONVEY_bom_jlcpcb.csv"), os.path.join(FAB, "CONVEY_cpl_jlcpcb_top.csv")
if os.path.exists(BOM_F) and os.path.exists(CPL_F):
    import csv
    def _desig(p):
        with open(p, encoding="utf-8-sig", newline="") as fh:
            return [d.strip() for row in csv.DictReader(fh) for d in (row.get("Designator") or "").split(",") if d.strip()]
    bom_refs, cpl_refs = _desig(BOM_F), _desig(CPL_F)
    leak = sorted(EXP["unfitted"] & (set(bom_refs) | set(cpl_refs)))
    check("unfitted parts are absent from the BOM and from the placement file", not leak and bool(bom_refs) and bool(cpl_refs),
          f"found {leak}; BOM {len(bom_refs)} designators, placement {len(cpl_refs)} rows")
    want_bom = set(comps) - EXP["unfitted"] - EXP["not_in_bom"]
    check("BOM designators == netlist parts minus unfitted and never-fitted, each exactly once",
          sorted(bom_refs) == sorted(want_bom),
          f"missing {sorted(want_bom - set(bom_refs))} extra {sorted(set(bom_refs) - want_bom)} "
          f"duplicates {sorted({r for r in bom_refs if bom_refs.count(r) > 1})}")
    check("placement rows are BOM parts, each exactly once",
          set(cpl_refs) <= set(bom_refs) and len(cpl_refs) == len(set(cpl_refs)),
          f"not in BOM {sorted(set(cpl_refs) - set(bom_refs))} duplicates {sorted({r for r in cpl_refs if cpl_refs.count(r) > 1})}")
    want_cpl = set(bom_refs) - EXP["hand_solder"]
    check(f"placement rows == BOM parts minus the hand-solder kit {sorted(EXP['hand_solder'])}",
          set(cpl_refs) == want_cpl and EXP["hand_solder"] <= set(bom_refs),
          f"missing from placement {sorted(want_cpl - set(cpl_refs))} extra {sorted(set(cpl_refs) - want_cpl)}")
elif IN_PLACE:
    check("BOM and placement file exist in ../fab", False, f"{BOM_F} / {CPL_F}")
else:
    note("SKIP", "BOM / placement checks for unfitted parts", "no ../fab folder beside this project copy")

lay = find(pcb, "layers")[0]
cu = [l[1] for l in lay if isinstance(l, list) and len(l) > 2 and l[2] == "signal"]
check(f"copper layers == {EXP['copper_layers']}", len(cu) == EXP["copper_layers"], ", ".join(cu))

# ---------------- 3. connectivity ----------------
print("\n=== 3. CONNECTIVITY ===")
board_nets = set(re.findall(r'\(net "([^"]*)"\)', raw))
seg = raw[raw.find("(nets"):]
sch_nets = set(re.findall(r'\(name "([^"]*)"\)', net_text[net_text.find("(nets"):]))
real = {n for n in board_nets if not n.startswith("unconnected-")}
unconn = board_nets - real
check(f"real nets on board == {EXP['real_nets']}", len(real) == EXP["real_nets"], f"got {len(real)}")
check(f"unconnected-* auto-nets == {EXP['unconnected_nets']}", len(unconn) == EXP["unconnected_nets"],
      f"got {len(unconn)} (one per no_connect pin, expected, not a defect)")
missing = sch_nets - board_nets
# H1-H4's pads carry NO net on the board ON PURPOSE (a chassis must never bond the
# domains), while the netlist emits their no_connect stubs as unconnected-(Hx-Pad1).
# Those four have no board-side counterpart by design; everything else must still match.
missing -= {f"unconnected-(H{i}-Pad1)" for i in (1, 2, 3, 4)}
check("every schematic net present on the board", not missing, f"missing {sorted(missing)[:6]}")

npads = len(re.findall(re.escape(NL) + r"\t\t\(pad ", raw))
# Scope to PAD net entries. A pad sits at 2 tabs and its (net "...") child at 3, whereas a
# zone's (net "...") sits at 2. An unscoped r'\(net "' would count the plane zones as
# pads and report a pad change that had not happened.
nnet = len(re.findall(re.escape(NL) + r"\t\t\t\(net \"", raw))
check(f"pads == {EXP['pads']}", npads == EXP["pads"], f"got {npads}")

# Per-pad records (offline): (ref, number, net or "", kind, has copper layer).
PADS = []
for r, b in refs.items():
    for pd in blocks(b, NL + "\t\t(pad "):
        hm = re.match(r'\s*\(pad "([^"]*)" (\w+)', pd)
        num, kind = (hm.group(1), hm.group(2)) if hm else ("?", "?")
        nm = re.search(re.escape(NL) + r'\t\t\t\(net "([^"]*)"\)', pd)
        lm = re.search(r'\(layers ([^)]*)\)', pd)
        has_cu = bool(lm and ".Cu" in lm.group(1))
        PADS.append((r, num, nm.group(1) if nm else "", kind, has_cu))
# Say what the net-less pads really are (paste/mask apertures, mounting-hole pads, other NPTH,
# other copper) instead of assuming they are all paste apertures.
nl_ap = [f"{r}.{n or '-'}" for r, n, nt, k, c in PADS if not nt and not c]
nl_mh = [f"{r}.{n or '-'}" for r, n, nt, k, c in PADS if not nt and c and r in MHOLES]
nl_np = [f"{r}.{n or '-'}" for r, n, nt, k, c in PADS if not nt and c and r not in MHOLES and k == "np_thru_hole"]
nl_ot = [f"{r}.{n or '-'}" for r, n, nt, k, c in PADS if not nt and c and r not in MHOLES and k != "np_thru_hole"]
def _refs_of(lst): return ",".join(sorted({x.split(".")[0] for x in lst})) or "none"
check(f"pads carrying a net == {EXP['pads_netted']}", nnet == EXP["pads_netted"],
      f"got {nnet}; the {npads-nnet} without: {len(nl_ap)} paste/mask-only apertures ({_refs_of(nl_ap)}), "
      f"{len(nl_mh)} mounting-hole pads ({_refs_of(nl_mh)}), {len(nl_np)} other NPTH ({_refs_of(nl_np)}), "
      f"{len(nl_ot)} other net-less copper pads {nl_ot[:6]}")

# Offline pad-net parity. Every NUMBERED pad's board net must equal the netlist net of
# (ref, pin); every netlist pin of a placed part must have a pad. Pads with no number (paste
# apertures, NPTH) are skipped. Only exemption: mounting-hole pads that are net-less on the board
# while the netlist carries their no_connect stub (unconnected-(Hx-Pad1)), the deliberate
# no-chassis-bond case described in the expected-baseline comment.
nl_map, nl_dup = {}, []
for nn in find(find(net, "nets")[0], "net"):
    nname = val(nn, "name")
    for nd in find(nn, "node"):
        key = (val(nd, "ref"), val(nd, "pin"))
        if key in nl_map and nl_map[key] != nname: nl_dup.append(key)
        nl_map[key] = nname
bd_map = collections.defaultdict(set)
for r, num, nt, k, c in PADS:
    if num == "": continue
    bd_map[(r, num)].add(nt)
pn_bad, pn_exempt = [], 0
for key, nets_ in sorted(bd_map.items()):
    want = nl_map.get(key)
    if len(nets_) > 1:
        pn_bad.append(f"{key[0]}.{key[1]} board pads disagree {sorted(nets_)}"); continue
    got = next(iter(nets_))
    if want is None:
        if got: pn_bad.append(f"{key[0]}.{key[1]} board {got!r}, pin not in netlist")
        continue
    if got == want: continue
    if key[0] in MHOLES and got == "" and want.startswith("unconnected-("):
        pn_exempt += 1; continue
    pn_bad.append(f"{key[0]}.{key[1]} board {got or '(none)'!r} netlist {want!r}")
for key in sorted(nl_map):
    if key[0] in refs and key not in bd_map:
        pn_bad.append(f"{key[0]}.{key[1]} netlist pin {nl_map[key]!r} has no board pad")
for key in nl_dup: pn_bad.append(f"{key[0]}.{key[1]} appears in two netlist nets")
check("pad-net parity: every numbered board pad's net == netlist net of (ref, pin)",
      not pn_bad and len(bd_map) > 400,
      f"{len(bd_map)} numbered pads compared, {pn_exempt} mounting-hole no_connect stubs exempt, "
      f"{len(pn_bad)} mismatches {pn_bad[:6]}")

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
                # A circle stores (center) and (end), a point ON the rim. Collecting
                # those two as if they were corners understates the courtyard by the
                # radius on three sides and hides real overlaps (TP4's courtyard is a
                # circle), so expand the circle to its full extent.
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

# Exception: J2 is a RIGHT-ANGLE 2x08 header. Its mating pins overhang the bottom board
# edge BY DESIGN (courtyard about 6.9 mm past it): the pads and all copper stay on the board
# (drills at y 100.23/102.77); only the courtyard/silk/3D extend past y=106.5. Any OTHER
# footprint outside is still a defect.
# Exception: J5 is a JST PH header (a different connector family from the JST ZH electrode
# connectors). Its stock courtyard extends up to 0.35 mm past the LEFT board edge; the
# connector body and all copper stay inside. The bound below keeps the exception tight.
J5_OVERHANG = 0.35
outside = [r for r, (bb, _) in geom.items()
           if r not in ("J2", "J5")
           and not all(inside_outline(px, py) for px, py in
                       ((bb[0], bb[1]), (bb[2], bb[1]), (bb[0], bb[3]), (bb[2], bb[3])))]
check("every footprint inside the rounded outline", not outside,
      f"outside: {outside} (J2 right-angle overhang and J5 courtyard excepted by design)")
if "J5" in geom:
    _bb = geom["J5"][0]
    check(f"J5 courtyard overhang past the left edge <= {J5_OVERHANG} mm and nowhere else",
          _bb[0] >= bx0 - J5_OVERHANG - 1e-6 and _bb[2] <= bx1 and _bb[1] >= by0 and _bb[3] <= by1,
          f"bbox x {_bb[0]:.3f}..{_bb[2]:.3f}, y {_bb[1]:.3f}..{_bb[3]:.3f}")

# Copper must clear the board edge by min_copper_edge_clearance (0.5 mm), INCLUDING the
# arcs. A circular pad must be checked as a circle: H1-H4's round hole pads sit concentric
# with the R=5 corner arcs, where the corners of a bounding box would overstate their
# reach toward the edge. Same circle-as-box trap as the courtyards.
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
# H1-H4 are circular (hole and courtyard): the same circle-as-box trap as the edge
# check. A part near a hole can sit inside the hole courtyard's BOX while clearing its
# CIRCLE. Treat holes as circles.
HOLE_R = 3.45  # courtyard circle radius of the M3 mounting-hole footprint (3.2 mm head outline + 0.25)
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
    # The rule area must span the FULL board width: a zone narrower than the outline would
    # leave a gap at each end that copper could route around, silently defeating the keep-out.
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
        # NO `continue` here. The straddlers are the only parts that can fail the
        # wrong-side test below (rotated 180 deg, a straddler puts its isolated pins in
        # the HOST region and its host pins in the ISOLATED region), so they must not be
        # exempt from it.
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
    # pads are (net, min_x, min_y, max_x, max_y, shape): the barrier runs in y, so this
    # must compare y (indices 2 and 4). Comparing x (1 and 3) would leave `lo`/`hi` empty
    # (x is 94.5..158.5, never <= 64) and make BOTH checks below vacuous.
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
# KiCad 10 also routes ARC tracks, serialized as top-level "(arc": a band check that reads
# only segments and vias would pass an arc curving through the barrier. Include the arc's
# (mid ...) point too: an arc can bulge into the band even when both endpoints clear it.
arcs = [a for a in blocks(raw, NL + "\t(arc")]
vias = [v for v in blocks(raw, NL + "\t(via")]

def arc_y_extent(sx, sy, mx, my, ex_, ey_):
    """True y extent of the circular arc start -> mid -> end (an arc's extreme y can lie
    between its sample points)."""
    d = 2 * (sx*(my-ey_) + mx*(ey_-sy) + ex_*(sy-my))
    if abs(d) < 1e-12: return min(sy, my, ey_), max(sy, my, ey_)     # collinear
    ux = ((sx*sx+sy*sy)*(my-ey_) + (mx*mx+my*my)*(ey_-sy) + (ex_*ex_+ey_*ey_)*(sy-my)) / d
    uy = ((sx*sx+sy*sy)*(ex_-mx) + (mx*mx+my*my)*(sx-ex_) + (ex_*ex_+ey_*ey_)*(mx-sx)) / d
    rr = math.hypot(sx-ux, sy-uy)
    a0, am, a1 = (math.atan2(py-uy, px-ux) for px, py in ((sx, sy), (mx, my), (ex_, ey_)))
    def ccw_between(a, b, c):       # is b on the ccw sweep from a to c
        return (b - a) % (2*math.pi) <= (c - a) % (2*math.pi)
    ccw = ccw_between(a0, am, a1)
    ys = [sy, ey_]
    for ang in (math.pi/2, -math.pi/2):
        inside = ccw_between(a0, ang, a1) if ccw else ccw_between(a1, ang, a0)
        if inside: ys.append(uy + rr*math.sin(ang))
    return min(ys), max(ys)

def copper_y_extent(t):
    """y extent of the COPPER of a segment, arc or via: centreline +/- half the track width,
    or the via centre +/- its radius. A centreline-only test would pass a track whose edge
    (or a via whose ring) enters the band."""
    pts = {k: (float(a), float(b)) for k, a, b in re.findall(r'\((start|mid|end|at) ([-\d.]+) ([-\d.]+)\)', t)}
    wm = re.search(r'\((?:width|size) ([\d.]+)\)', t)
    if not pts or not wm: return None
    half = float(wm.group(1)) / 2
    if "mid" in pts and "start" in pts and "end" in pts:
        lo, hi = arc_y_extent(*pts["start"], *pts["mid"], *pts["end"])
    else:
        ys = [p[1] for p in pts.values()]; lo, hi = min(ys), max(ys)
    return lo - half, hi + half

inband, unparsed_band = [], 0
for t in tracks + arcs + vias:
    e = copper_y_extent(t)
    if e is None: unparsed_band += 1; continue
    if not (e[1] <= BAND0 or e[0] >= BAND1):
        xy = re.search(r'\((?:start|at) ([-\d.]+) ([-\d.]+)\)', t)
        intr = min(e[1] - BAND0, BAND1 - e[0])
        inband.append(f"({xy.group(1)},{xy.group(2)}) {intr:.3f} mm in")
check("no track, arc or via crosses the band", not inband and unparsed_band == 0,
      f"{len(tracks)} tracks / {len(arcs)} arcs / {len(vias)} vias on the board, {len(inband)} in the band "
      f"(copper edge incl. half width / via radius) {inband[:4]}" + (f", {unparsed_band} UNPARSED" if unparsed_band else ""))

# ---------------- 6. footprint & 3D resolution ----------------
print("\n=== 6. FOOTPRINTS & 3D MODELS ===")
LIBRE = re.compile(r'\(lib \(name "([^"]*)"\) ?\(type "([^"]*)"\) ?\(uri "([^"]*)"\)')
# ${KIPRJMOD} maps to the project directory (a copy resolves its own files).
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

def resolve(p):
    for a, b in VARS.items(): p = p.replace(a, b)
    return p.replace("/", os.sep)
unres, nomodel = [], []
MODELS = {}                         # ref -> [model block text]; EVERY model entry, not only the first
for r, b in refs.items():
    fp = re.search(r'\(footprint "([^"]*)"', b).group(1)
    lib, name = fp.split(":", 1) if ":" in fp else ("", fp)
    path = None
    for tbl in (proj_t, glob_t):
        if lib in tbl:
            q = os.path.join(tbl[lib], name + ".kicad_mod")
            if os.path.exists(q): path = q; break
    if not path: unres.append((r, fp))
    mods = list(blocks(b, NL + "\t\t(model "))
    MODELS[r] = mods
    if not mods:
        nomodel.append((r, "no model tag"))
        continue
    gone = [m.group(1) for m in (re.search(r'\(model "([^"]*)"', mb) for mb in mods)
            if not m or not os.path.exists(resolve(m.group(1)))]
    if gone or any(not re.search(r'\(model "([^"]*)"', mb) for mb in mods):
        nomodel.append((r, f"file missing: {gone}"))
check("every footprint resolves through the lib tables", not unres, f"{unres[:4]}")
n_mod_entries = sum(len(v) for v in MODELS.values())
check(f"3D models present == {EXP['models_ok']}/{EXP['footprints']}",
      len(refs)-len(nomodel) == EXP["models_ok"] and {r for r,_ in nomodel} == EXP["no_model"],
      f"{len(refs)-len(nomodel)}/{EXP['footprints']}; without: {sorted(r for r,_ in nomodel)} "
      f"(expected {sorted(EXP['no_model'])}: holes, test pad, solder jumper and fiducials have none by design); "
      f"{n_mod_entries} model entries checked, every one must resolve "
      f"{[x for x in nomodel if x[1] != 'no model tag'][:3]}")

# A pad's `at` angle is ABSOLUTE in KiCad's format, not relative to its footprint. A
# script-generated board that puts the rotation only on the footprint leaves every pad
# SHAPE at 0 deg while its CENTRE rotates, which silently overlaps the adjacent pads of
# rotated fine-pitch parts. Assert the angle is carried on every pad of every rotated
# footprint.
padrot = []
for r, b in refs.items():
    at = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', b)
    fang = float(at.group(3) or 0)
    if fang % 360 == 0: continue
    for pd in blocks(b, NL + "\t\t(pad "):
        pm = re.search(r'\(at (-?[\d.]+) (-?[\d.]+)(?: (-?[\d.]+))?\)', pd)
        if not pm: continue
        pang = float(pm.group(3)) if pm.group(3) else 0.0
        # Compare MODULO 360. KiCad may store a footprint's -90 as 270 on each of its pads,
        # the same physical angle; an exact equality test would report a false mismatch on
        # the one check that must stay trustworthy. Fold into [0,180].
        delta = (pang - fang) % 360.0
        if min(delta, 360.0 - delta) > 1e-6:
            num = re.match(r'\s*\(pad "?([^"\s)]+)"?', pd).group(1)
            padrot.append(f"{r}.{num}({pang:g} vs {fang:g})")
check("rotated footprints carry that rotation on every pad", not padrot,
      f"{len(padrot)} mismatched: {padrot[:4]}")

# Each part STEP model in CONVEY.3dshapes needs its own X rotation: a blanket "+90 about X
# for every Y-up STEP" hangs bodies BELOW the board or turns them upside down. Assert the
# per-model rotation under which a kicad-cli render shows each body on top of the board,
# lid and markings up, not a uniform value.
STEP_ROT = {"ASEM1-2.048MHZ.step": -90.0, "ICM-42688-P.step": -90.0,
            "JST_ZH_B2B-ZR_1x02.step": -90.0, "REM1-0512S.step": -90.0,
            "IMB0105S12.step": 0.0}  # built in the KiCad frame (z up), body on top of the board
badrot, vendor_seen = [], 0
for r, mods in MODELS.items():
    for mb in mods:                 # every model entry of the footprint
        pm = re.search(r'\(model "([^"]*)"', mb)
        if not pm or "CONVEY.3dshapes" not in pm.group(1): continue
        vendor_seen += 1
        name = pm.group(1).rsplit("/", 1)[-1]
        want = STEP_ROT.get(name)
        rm = re.search(r'\(rotate\s*\(xyz ([-\d.]+) ([-\d.]+) ([-\d.]+)\)', mb)
        rx = float(rm.group(1)) if rm else 0.0        # KiCad's default when rotate is absent
        if want is None or abs(rx - want) > 1e-6:
            badrot.append((r, name, rx, want))
check("vendor STEP models carry their render-verified X rotation", not badrot, f"{badrot}")
check(f"STEP rotation check saw {EXP['vendor_models']} vendor (CONVEY.3dshapes) models",
      vendor_seen == EXP["vendor_models"], f"saw {vendor_seen} (anti-vacuity: a renamed path must not empty the check)")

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

# Net class assignment from the project file. KiCad matches a netclass pattern as an
# anchored regex OR an anchored wildcard (our reading of KiCad's EDA_COMBINED_MATCHER for
# netclasses; section 9 cross-checks the result against pcbnew's own resolution).
ns = pro["net_settings"]
NC_PAT = ns.get("netclass_patterns") or []
NC_ASSIGN = ns.get("netclass_assignments") or {}
def nc_match(pattern, name):
    try:
        if re.fullmatch(pattern, name): return True
    except re.error:
        pass
    return fnmatch.fnmatchcase(name, pattern)
def classes_of(n):
    s = {p["netclass"] for p in NC_PAT if nc_match(p["pattern"], n)}
    a = NC_ASSIGN.get(n)
    if a: s |= set(a if isinstance(a, list) else [a])
    return s
dead = [f'{p["pattern"]}->{p["netclass"]}' for p in NC_PAT if not any(nc_match(p["pattern"], n) for n in board_nets)]
check("every netclass pattern matches at least one board net (no dead pattern)", not dead and bool(NC_PAT),
      f"{len(NC_PAT)} patterns, dead: {dead}")
nc_power = {n for n in real if "Power" in classes_of(n)}
check("nets in class Power == the width-check POWER set (W_POWER)", nc_power == W_POWER,
      f"missing from Power {sorted(W_POWER - nc_power)}, extra in Power {sorted(nc_power - W_POWER)}")
inx = sorted(n for n in real if re.fullmatch(r"IN\d+[PN]", n))
bad_inx = [f"{n}:{sorted(classes_of(n)) or 'Default'}" for n in inx if classes_of(n) != {"Fine"}]
check("IN*P / IN*N nets resolve to class Fine (and only Fine)", len(inx) == 16 and not bad_inx,
      f"{len(inx)} IN nets, wrong: {bad_inx[:6]}")

# Severity pinning. KiCad defaults clearance/shorting_items/unconnected_items to error;
# the rest of MUST_ERROR are raised to error in the project file.
rs = pro["board"]["design_settings"].get("rule_severities", {})
sev_err = [k for k in MUST_ERROR if rs.get(k) == "error"]
sev_warn = [k for k in MUST_ERROR if rs.get(k) == "warning"]
sev_bad = [f"{k}={rs.get(k, 'ABSENT')}" for k in MUST_ERROR if rs.get(k) not in ("error", "warning")]
check(f"DRC severities: MUST_ERROR keys pinned ({'STRICT' if STRICT_SEVERITIES else 'lenient: warning allowed'})",
      not sev_bad and (not STRICT_SEVERITIES or not sev_warn),
      f"{len(sev_err)}/{len(MUST_ERROR)} at error" + (f"; still warning: {sev_warn}" if sev_warn else "")
      + (f"; NOT PINNED: {sev_bad}" if sev_bad else ""))
if sev_warn and not STRICT_SEVERITIES:
    note("WARN", "MUST_ERROR keys still at warning in CONVEY.kicad_pro (set STRICT_SEVERITIES = True once raised)",
         ", ".join(sev_warn))

# ---------------- 7b. TRACK WIDTH CONVENTION ----------------
# Loads (data sheet, typical): ADS1299 IAVDD 7.14 mA, IDVDD 1 mA (SBAS499C p. 11); ASEM1
# oscillator 7 mA (15 mA max, no load); IMB0105S12 12 V x 84 mA at 80 % efficiency (data sheet typ.), so about
# 0.25 A from 5 V at full load (calculated). IPC-2221 external layer, 1 oz, 10 C rise (estimate):
# 0.127 mm = 0.53 A, 0.20 = 0.74 A, 0.30 = 1.0 A, 0.45 = 1.34 A. No net on this board is limited
# by current capacity; the convention exists for robustness (etch yield, nicks, mask
# registration) and supply impedance.
print("\n=== 7b. TRACK WIDTH CONVENTION ===")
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
# Each field is read on its own, so a reordered or extra token cannot make the parse skip
# a segment, and the parsed count is asserted against the raw count. Arc tracks are included
# (start/end as the node points). A net-less track is kept (net "") instead of being skipped.
def parse_track(t):
    s = re.search(r'\(start (-?[\d.]+) (-?[\d.]+)\)', t); e = re.search(r'\(end (-?[\d.]+) (-?[\d.]+)\)', t)
    w = re.search(r'\(width ([\d.]+)\)', t); l = re.search(r'\(layer "([^"]+)"\)', t)
    n = re.search(r'\(net "([^"]*)"\)', t)
    if not (s and e and w and l): return None
    return (n.group(1) if n else "", l.group(1), float(s.group(1)), float(s.group(2)),
            float(e.group(1)), float(e.group(2)), float(w.group(1)))
W_segs, w_parsed, w_zero = [], 0, 0
for t in tracks + arcs:
    p = parse_track(t)
    if p is None: continue
    w_parsed += 1
    if math.hypot(p[4] - p[2], p[5] - p[3]) < 0.003: w_zero += 1; continue
    W_segs.append(p)
assert W_segs, "no segments parsed for the width check"
W_pads = []                      # (net, cx, cy, mindim)
for r, (bb, pl) in geom.items():
    for (pn, x0, y0, x1, y1, shape) in pl:
        if pn: W_pads.append((pn, (x0 + x1) / 2, (y0 + y1) / 2, min(x1 - x0, y1 - y0), r))
W_vias = []
for v in vias:
    a = re.search(r'\(at ([-\d.]+) ([-\d.]+)\)', v); n = re.search(r'\(net "([^"]*)"\)', v)
    if a and n: W_vias.append((n.group(1), float(a.group(1)), float(a.group(2))))
# The sense exemption applies only to the net of the R53/R55 pad it is counted from
# (AVDD_5V at R53.1, DVDD_3V3 at R55.1), not to every POWER net within SENSE_R.
sense_pts = [(pn, px, py) for (pn, px, py, md, r) in W_pads if r in ("R53", "R55") and pn in W_POWER]
def w_near_fine(net, x, y, target):
    return any(pn == net and md < target + 0.15 and math.hypot(px - x, py - y) <= NECK_R for (pn, px, py, md, r) in W_pads)
def w_near_sense(net, x, y):
    return any(sn == net and math.hypot(px - x, py - y) <= SENSE_R for (sn, px, py) in sense_pts)
below_board = [s for s in W_segs if s[6] < 0.127 - 1e-6]
check("no track narrower than the 0.127 mm board minimum", not below_board, f"{len(below_board)} segments")
viol = collections.defaultdict(list); subtarget = collections.Counter()
for (net_, layer, x1, y1, x2, y2, w) in W_segs:
    cls = w_class(net_)
    if cls == "POWER" and (w_near_sense(net_, x1, y1) or w_near_sense(net_, x2, y2)): cls = "ANALOG"
    target, floor, neck = W_RULE[cls]
    if w < target - 1e-6:
        subtarget[cls] += 1
        need = neck if (w_near_fine(net_, x1, y1, target) or w_near_fine(net_, x2, y2, target)) else floor
        if w < need - 1e-6: viol[cls].append(f"{net_} {layer} {w:.3f}<{need} at ({x1:.2f},{y1:.2f})")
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
for (net_, layer, x, y), idx in W_nodes.items():
    ws = {round(W_segs[i][6], 3) for i in idx}
    if len(ws) < 2 or w_on_pad_or_via(net_, x, y): continue
    wide = max(ws)
    if w_near_fine(net_, x, y, wide) or any(vn == net_ and math.hypot(vx - x, vy - y) <= NECK_R for (vn, vx, vy) in W_vias): continue
    steps.append(f"{net_} {layer} {sorted(ws)} at ({x},{y})")
check("no mid-trace width step outside a neck zone (steps only at pads/vias)", not steps, f"{len(steps)}: {steps[:4]}")
pw = [s for s in W_segs if s[0] in W_POWER]
check("POWER nets: narrowest segment >= 0.25 outside LGA/sense exceptions",
      all(s[6] >= 0.25 - 1e-6 or w_near_fine(s[0], s[2], s[3], 0.45) or w_near_fine(s[0], s[4], s[5], 0.45) or w_near_sense(s[0], s[2], s[3]) or w_near_sense(s[0], s[4], s[5]) for s in pw),
      "; ".join(f"{n}:{min(s[6] for s in pw if s[0]==n):.3f}" for n in sorted(W_POWER) if any(s[0] == n for s in pw)))
n_raw_tracks = len(re.findall(re.escape(NL) + r"\t\((?:segment|arc)(?=\s)", raw))
check("width check parsed every track (segments + arcs) on the board",
      w_parsed == n_raw_tracks == len(tracks) + len(arcs) and n_raw_tracks > 0,
      f"parsed {w_parsed} of {n_raw_tracks} raw ({len(tracks)} segment + {len(arcs)} arc blocks), {w_zero} zero-length skipped")

# ---------------- 7c. plane layers ----------------
print("\n=== 7c. PLANE LAYERS CARRY NO TRACKS ===")
PL_T = [p for p in (parse_track(t) for t in tracks + arcs) if p]      # zero-length ones included
pl_in1 = [p for p in PL_T if p[1] == "In1.Cu"]
check("no track segment on In1.Cu (ground plane on both sides of the barrier)", len(pl_in1) == 0 and len(PL_T) == w_parsed,
      f"{len(pl_in1)} segments on In1.Cu " + str(sorted({p[0] for p in pl_in1})[:8]) + f"; {len(PL_T)} tracks read")
pl_in2 = collections.defaultdict(float)
for p in PL_T:
    if p[1] == "In2.Cu": pl_in2[p[0]] += math.hypot(p[4] - p[2], p[5] - p[3])
pl_acc = EXP["in2_tracks"]
pl_bad = {n: round(l, 2) for n, l in pl_in2.items() if n not in pl_acc or l > pl_acc[n] + 1e-6}
check(f"tracks on In2.Cu == accepted list {dict(sorted(pl_acc.items())) or 'NONE'} (per net, length ceiling in mm)",
      not pl_bad, f"not accepted or too long: {dict(sorted(pl_bad.items()))}; on In2.Cu now: "
      f"{ {n: round(l, 2) for n, l in sorted(pl_in2.items())} }, total {sum(pl_in2.values()):.2f} mm")

# A drawn shape on a copper layer is copper that no track or zone check sees.
GR_TAGS = ("gr_line", "gr_arc", "gr_poly", "gr_rect", "gr_circle", "gr_curve", "gr_bbox", "gr_text", "gr_vector", "image", "dimension", "table", "barcode")
gr_all, gr_cu = 0, []
for _tag in GR_TAGS:
    for _b in blocks(raw, NL + "\t(" + _tag):
        gr_all += 1
        _m = re.search(r'\(layers? ((?:"[^"]+"\s*)+)[^()]*\)', _b)
        _ls = re.findall(r'"([^"]+)"', _m.group(1)) if _m else []
        if any(l.endswith(".Cu") or l.startswith("*") or "&" in l for l in _ls):
            gr_cu.append(f"{_tag} on {','.join(_ls)}")
check("no board-level drawing (line, arc, polygon, text, image) on a copper layer", not gr_cu and gr_all > 0,
      f"{gr_all} board-level drawings read, {len(gr_cu)} on copper {gr_cu[:4]}")

# ---------------- 8. DRC ----------------
TMP = tempfile.mkdtemp(prefix="convey_gate_")
drc_ran = erc_ran = False
if RUN_DRC:
    print("\n=== 8. DRC (kicad-cli, run in the project directory) ===")
    out = os.path.join(TMP, "drc_report.json")
    kept_copy = os.path.join(K, "drc_report.json")
    for p in [out] + ([kept_copy] if IN_PLACE else []):
        if os.path.exists(p): os.remove(p)          # never read a stale report
    try:
        pr = subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity",
                             "--all-track-errors", "--output", out, PCB],
                            capture_output=True, text=True, cwd=K)
        rc = pr.returncode
    except OSError as e:
        rc = f"could not start kicad-cli: {e}"
    check("kicad-cli DRC ran (exit code 0, fresh report written)", rc == 0 and os.path.exists(out),
          f"rc {rc}, report {out}")
    if rc == 0 and os.path.exists(out):
        drc_ran = True
        j = json.load(open(out, encoding="utf-8"))
        if IN_PLACE: shutil.copyfile(out, kept_copy)    # the latest report, kept beside the board
        c = collections.Counter((v["type"], v["severity"]) for v in j["violations"])
        err = sum(n for (t, s), n in c.items() if s == "error")
        warn = sum(n for (t, s), n in c.items() if s == "warning")
        for (t, s), n in c.most_common(): print(f"      {n:>4}  {t}  [{s}]")
        known = c.get(("shorting_items", "error"), 0) + c.get(("solder_mask_bridge", "error"), 0)
        check("no DRC errors at all", err == 0, f"{err} errors")
        # Pad shapes that did not rotate with their footprint (section 6) overlap adjacent
        # pads and show up here as shorts and mask bridges.
        check("no shorting_items / solder_mask_bridge", known == 0, f"{known}")
        check("no lib_footprint_mismatch", c.get(("lib_footprint_mismatch", "warning"), 0) == 0,
              f"{c.get(('lib_footprint_mismatch','warning'),0)} (a pad-angle defect also shows up here)")
        un = j.get("unconnected_items", [])
        check("no unconnected items (DRC)", len(un) == 0,
              f"{len(un)} {[(i['description'], i['pos']) for v in un[:3] for i in v.get('items', [])[:1]]}")
        par = j.get("schematic_parity", [])
        pc = collections.Counter((v["type"], v["severity"]) for v in par)
        check("no schematic parity items (DRC --schematic-parity)", len(par) == 0,
              f"{len(par)}: " + ", ".join(f"{t}[{s}] {n}" for (t, s), n in sorted(pc.items())))
        pg = collections.Counter((v["type"], v["description"][:64], "; ".join(i["description"][:40] for i in v.get("items", [])[:2]))
                                 for v in par)
        for (t, d, it), n in sorted(pg.items(), key=lambda kv: (kv[0][0], kv[0][2])):
            print(f"      parity {n:>3} x {t:<32} {d}  [{it}]")
        wgot = collections.Counter(t for (t, s), n in c.items() for _ in range(n) if s == "warning")
        wdiff = {t: (wgot.get(t, 0), EXP["drc_warnings"].get(t, 0))
                 for t in set(wgot) | set(EXP["drc_warnings"]) if wgot.get(t, 0) != EXP["drc_warnings"].get(t, 0)}
        check(f"DRC warnings == accepted baseline {dict(sorted(EXP['drc_warnings'].items()))}", not wdiff,
              f"{warn} warnings" + (f"; differ (got, expected): {wdiff}" if wdiff else ""))
else:
    print("\n=== 8. DRC: skipped (pass --drc, or --gate for the full gate) ===")
if RUN_ERC:
    print("\n=== 8b. ERC (kicad-cli, run in the project directory) ===")
    eout = os.path.join(TMP, "erc_report.json")
    try:
        pr = subprocess.run([CLI, "sch", "erc", "--format", "json", "--severity-all", "--output", eout, SCH],
                            capture_output=True, text=True, cwd=K)
        rc = pr.returncode
    except OSError as e:
        rc = f"could not start kicad-cli: {e}"
    check("kicad-cli ERC ran (exit code 0, fresh report written)", rc == 0 and os.path.exists(eout),
          f"rc {rc}, report {eout}")
    if rc == 0 and os.path.exists(eout):
        erc_ran = True
        ej = json.load(open(eout, encoding="utf-8"))
        ev = [v for sh in ej.get("sheets", []) for v in sh.get("violations", [])]
        ec = collections.Counter((v["type"], v["severity"]) for v in ev)
        for (t, s), n in ec.most_common(): print(f"      {n:>4}  {t}  [{s}]")
        check("ERC: 0 violations (all severities)", not ev and bool(ej.get("sheets")),
              f"{len(ev)} violations on {len(ej.get('sheets', []))} sheet(s)")
if ARGS.gate:
    check("gate mode: DRC and ERC both executed", drc_ran and erc_ran,
          f"DRC {'ran' if drc_ran else 'DID NOT RUN'}, ERC {'ran' if erc_ran else 'DID NOT RUN'}")
if RUN_DRC or RUN_ERC:
    print(f"      reports kept in {TMP}" + (" (DRC also copied to drc_report.json)" if IN_PLACE and drc_ran else ""))

# ---------------- 9. KEEPOUTS & ZONE FILL (pcbnew) ----------------
# kicad-cli 10.0.1 DRC does NOT report copper inside the barrier rule area on this board (a
# test track placed in the band raises no keepout violation), so every keepout is gated here
# geometrically, from the real copper shapes (filled zone polygons, pad/track/via polygons).
print("\n=== 9. KEEPOUTS & ZONE FILL (pcbnew geometry) ===")
try:
    import pcbnew
except ImportError:
    pcbnew = None
    check("pcbnew available for the keepout / zone-fill checks", False,
          'run with KiCad\'s python: "C:/Program Files/KiCad/10.0/bin/python.exe" verify_board.py ...')
if pcbnew is not None:
    IU = 1e6                                # nm per mm
    A_EPS = 1e-6 * IU * IU                  # 1 square micrometre, in nm^2
    ERR = int(0.001 * IU)                   # 1 um arc approximation, inside the true shape
    def P(x, y): return pcbnew.VECTOR2I(int(round(x * IU)), int(round(y * IU)))
    def mm(v): return (v.x / IU, v.y / IU)
    def rect(x0, y0, x1, y1):
        ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): ps.Append(int(round(x*IU)), int(round(y*IU)))
        return ps
    def inter(a, b):
        x = pcbnew.SHAPE_POLY_SET(a); x.BooleanIntersection(b); return x.Area()
    def shape_of(item, layer):
        ps = pcbnew.SHAPE_POLY_SET()
        item.TransformShapeToPolygon(ps, layer, 0, ERR, pcbnew.ERROR_INSIDE)
        return ps
    def pad_has_copper(p):
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH: return True
        d = p.GetDrillSize(); s = p.GetSize(pcbnew.F_Cu)
        return max(s.x, s.y) > max(d.x, d.y) + 1000           # NPTH flashed larger than its hole

    B = pcbnew.LoadBoard(PCB)
    if B is None:
        check("pcbnew loaded the board", False, PCB)
        sys.exit(1)
    CU = list(B.GetEnabledLayers().CuStack())
    LN = {l: pcbnew.LayerName(l) for l in CU}
    FPS = list(B.GetFootprints())
    ZONES = list(B.Zones()) + [z for f in FPS for z in f.Zones()]
    RULE = [z for z in ZONES if z.GetIsRuleArea()]
    FILLZ = [z for z in ZONES if not z.GetIsRuleArea()]

    # Copper inventory: (kind, label, layer, polyset, owner footprint ref or None)
    COPPER = []
    for t in B.GetTracks():
        cls = t.GetClass()
        if cls in ("PCB_TRACK", "PCB_ARC"):
            if t.GetLayer() in LN:
                s, e = mm(t.GetStart()), mm(t.GetEnd())
                COPPER.append(("track", f"{t.GetNetname()} {LN[t.GetLayer()]} ({s[0]:.3f},{s[1]:.3f})-({e[0]:.3f},{e[1]:.3f})",
                               t.GetLayer(), shape_of(t, t.GetLayer()), None))
        elif cls == "PCB_VIA":
            c = mm(t.GetPosition())
            for l in CU:
                if t.IsOnLayer(l):
                    COPPER.append(("via", f"{t.GetNetname()} via ({c[0]:.3f},{c[1]:.3f})", l, shape_of(t, l), None))
    for f in FPS:
        ref = f.GetReference()
        for p in f.Pads():
            if not pad_has_copper(p): continue
            for l in CU:
                if p.IsOnLayer(l) and p.FlashLayer(l):
                    COPPER.append(("pad", f"{ref}.{p.GetNumber() or '-'} {p.GetNetname()} {LN[l]}", l, shape_of(p, l), ref))
    FILLS = []                               # (zone label, layer, filled polyset)
    for z in FILLZ:
        for l in z.GetLayerSet().CuStack():
            if l in LN and z.HasFilledPolysForLayer(l):
                FILLS.append((f"zone {z.GetNetname() or z.GetZoneName()}", l, z.GetFilledPolysList(l)))
    n_kind = collections.Counter(k for k, *_ in COPPER)
    print(f"      copper inventory: {dict(n_kind)} item-layers, {len(FILLS)} filled zone layers, {len(RULE)} rule area(s)")

    # (a) filled zone copper vs the barrier band, from the FILLED polygons (not the outline bbox)
    band = rect(bx0 - 1, BAND0, bx1 + 1, BAND1)
    ctrl = rect(bx0 - 1, 70.0, bx1 + 1, 78.0)
    fhit = [f"{lab} {LN[l]} {inter(ps, band) / IU / IU:.4f} mm2" for lab, l, ps in FILLS if inter(ps, band) > A_EPS]
    fctl = sum(1 for lab, l, ps in FILLS if inter(ps, ctrl) > A_EPS)
    check(f"no filled zone copper inside the band y {BAND0:g}-{BAND1:g} on any copper layer", not fhit and bool(FILLS),
          f"{len(FILLS)} filled zone layers tested, {len(fhit)} intrude {fhit[:4]}")
    check("band test sees zone fill in the control band y 70-78 (anti-vacuity)", fctl > 0,
          f"{fctl} filled zone layers have copper in the control band")
    # Pin the set of copper zones and one fill piece per plane. An extra zone,
    # or a plane cut into islands, would pass every other check.
    zset = sorted((z.GetNetname(), LN[l]) for z in FILLZ for l in z.GetLayerSet().CuStack() if l in LN)
    check(f"copper zones == {sorted(EXP['plane_zones'])}", zset == sorted(EXP["plane_zones"]), f"got {zset}")
    pieces = {f"{lab[5:]} {LN[l]}": ps.OutlineCount() for lab, l, ps in FILLS}
    check("every plane fills as exactly one piece", len(pieces) == len(EXP["plane_zones"]) and all(v == 1 for v in pieces.values()),
          f"pieces per plane {pieces}")
    cu_draw = [f"{d.GetClass()} {LN[d.GetLayer()]}" for d in B.GetDrawings() if d.GetLayer() in LN]
    check("pcbnew sees no board-level drawing on a copper layer", not cu_draw, f"{len(cu_draw)}: {cu_draw[:4]}")
    areas = {f"{lab[5:]} {LN[l]}": ps.Area() / IU / IU for lab, l, ps in FILLS}
    a_bad = {k: round(areas.get(k, 0.0), 2) for k, v in EXP["plane_area"].items() if abs(areas.get(k, 0.0) - v) > EXP["plane_area_tol"]}
    check(f"filled area of each plane within {EXP['plane_area_tol']} mm2 of the release value", not a_bad and set(areas) == set(EXP["plane_area"]),
          f"now { {k: round(v, 2) for k, v in sorted(areas.items())} }; off {a_bad}")
    # Effective paste opening of every pad of an unfitted part, as pcbnew resolves it (pad, footprint
    # and board settings together): it must be closed. The text check in section 2 reads one line only.
    p_open = []
    for f in FPS:
        if f.GetReference() not in EXP["unfitted"]: continue
        for p in f.Pads():
            for pl, cl in ((pcbnew.F_Paste, pcbnew.F_Cu), (pcbnew.B_Paste, pcbnew.B_Cu)):
                if not p.IsOnLayer(pl): continue
                s, m = p.GetSize(cl), p.GetSolderPasteMargin(cl)
                if s.x + 2 * m.x > 0 and s.y + 2 * m.y > 0:
                    p_open.append(f"{f.GetReference()}.{p.GetNumber()} {(s.x + 2 * m.x) / IU:.3f} x {(s.y + 2 * m.y) / IU:.3f}")
    n_unf = sum(1 for f in FPS if f.GetReference() in EXP["unfitted"])
    check("effective paste opening of every pad of an unfitted part is closed (pcbnew)", not p_open and n_unf == len(EXP["unfitted"]),
          f"{n_unf} unfitted footprints read, open: {p_open[:6]}")
    # Stored fills must be current: gerbers are plotted from the STORED fill, and the GUI can
    # leave it stale. Refill a second in-memory copy and compare (nothing is saved).
    B2 = pcbnew.LoadBoard(PCB)
    B2.BuildConnectivity()
    before = {}
    for z in B2.Zones():
        if z.GetIsRuleArea(): continue
        for l in z.GetLayerSet().CuStack():
            if l in LN:
                before[(z.m_Uuid.AsString(), l)] = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(l)) if z.HasFilledPolysForLayer(l) else pcbnew.SHAPE_POLY_SET()
    pcbnew.ZONE_FILLER(B2).Fill(B2.Zones())
    stale = []
    for z in B2.Zones():
        if z.GetIsRuleArea(): continue
        for l in z.GetLayerSet().CuStack():
            if l not in LN: continue
            x = pcbnew.SHAPE_POLY_SET(before[(z.m_Uuid.AsString(), l)]); x.BooleanXor(z.GetFilledPolysList(l))
            if x.Area() > 0.01 * IU * IU:
                stale.append(f"{z.GetNetname()} {LN[l]} {x.Area() / IU / IU:.3f} mm2 differs")
    check("stored zone fills are current (in-memory refill differs by < 0.01 mm2 per zone layer)", not stale and bool(before),
          f"{len(before)} zone layers refilled, {len(stale)} stale {stale[:4]}")

    # Net class cross-check: section 7's offline pattern match vs pcbnew's resolution.
    ncx = []
    for n in sorted(real):
        ni = B.FindNet(n)
        if ni is None: ncx.append(f"{n}: not in pcbnew"); continue
        got = set(ni.GetNetClassName().split(",")) - {"Default", ""}
        want = classes_of(n) - {"Default"}
        if got != want: ncx.append(f"{n}: pcbnew {sorted(got)} offline {sorted(want)}")
    check("pcbnew net class resolution agrees with the offline pattern match", not ncx, f"{len(ncx)} differ {ncx[:4]}")

    # (b) mounting holes: NPTH, no copper, and nothing within hole_keepout_r of the centre
    mh = {f.GetReference(): f for f in FPS if str(f.GetFPID().GetLibNickname()) == "MountingHole"}
    check(f"mounting-hole footprints (MountingHole:*) == {sorted(EXP['mounting_holes'])}",
          set(mh) == EXP["mounting_holes"], f"got {sorted(mh)}")
    NP = EXP["npth_holes"]
    on = set(mh) if NP is True else (set(NP) & set(mh) if NP else set())
    if NP and NP is not True and set(NP) - set(mh):
        check("npth_holes refs exist", False, f"unknown {sorted(set(NP) - set(mh))}")
    R_KO = EXP["hole_keepout_r"]
    def first_hit_dist(ps, c, rmax):
        """Smallest clearance (mm, 0.01 resolution) at which ps collides with point c."""
        lo, hi = 0.0, rmax
        if ps.Collide(c, 0): return 0.0
        for _ in range(12):
            m = (lo + hi) / 2
            if ps.Collide(c, int(m * IU)): hi = m
            else: lo = m
        return hi
    for ref in sorted(mh):
        f = mh[ref]
        hp = max(f.Pads(), key=lambda p: max(p.GetDrillSize().x, p.GetDrillSize().y))
        c = hp.GetPosition(); cm = mm(c)
        if ref not in on:
            note("SKIP", f"{ref}: NPTH + {R_KO:g} mm copper keepout not enforced (EXP npth_holes)",
                 f"hole at ({cm[0]:.2f},{cm[1]:.2f}), {sum(1 for p in f.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH)} plated pad(s) today")
            continue
        ATTR = {pcbnew.PAD_ATTRIB_PTH: "PTH", pcbnew.PAD_ATTRIB_SMD: "SMD", pcbnew.PAD_ATTRIB_CONN: "CONN",
                pcbnew.PAD_ATTRIB_NPTH: "NPTH"}
        npth_bad = [f"pad {p.GetNumber() or '-'} {ATTR.get(p.GetAttribute(), p.GetAttribute())}{' with copper' if pad_has_copper(p) else ''}"
                    for p in f.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH or pad_has_copper(p)]
        check(f"{ref}: every pad is NPTH with no copper", not npth_bad and len(list(f.Pads())) > 0,
              f"{len(list(f.Pads()))} pad(s) {npth_bad[:4]}")
        clr = int((R_KO - 0.0005) * IU)
        hits = []
        for kind, lab, l, ps, owner in COPPER:
            if owner == ref: continue
            if ps.Collide(c, clr): hits.append(f"{kind} {lab} at r {first_hit_dist(ps, c, R_KO):.2f}")
        for lab, l, ps in FILLS:
            if ps.Collide(c, clr): hits.append(f"{lab} {LN[l]} fill at r {first_hit_dist(ps, c, R_KO):.2f}")
        check(f"{ref}: no copper (track/via/pad/zone fill, any layer) within {R_KO:g} mm of the hole centre",
              not hits, f"hole ({cm[0]:.2f},{cm[1]:.2f}); {len(hits)} hits {hits[:4]}")

    # (c) generic rule-area check: no forbidden copper inside any keepout
    check(f"rule areas (keepouts) on the board == {EXP['rule_areas']}", len(RULE) == EXP["rule_areas"],
          f"got {len(RULE)}: {[z.GetZoneName() or '(unnamed)' for z in RULE]}")
    for z in RULE:
        zname = z.GetZoneName() or "(unnamed)"
        owner = z.GetParentFootprint().GetReference() if z.GetParentFootprint() else None
        layers = [l for l in z.GetLayerSet().CuStack() if l in LN]
        outline = z.Outline()
        obb = outline.BBox()
        forb = {"track": z.GetDoNotAllowTracks(), "via": z.GetDoNotAllowVias(), "pad": z.GetDoNotAllowPads()}
        hits, tested = [], 0
        for kind, lab, l, ps, own in COPPER:
            if not forb.get(kind) or l not in layers or (owner and own == owner): continue
            if not ps.BBox().Intersects(obb): continue
            tested += 1
            a = inter(ps, outline)
            if a > A_EPS: hits.append(f"{kind} {lab} {a / IU / IU:.4f} mm2")
        if z.GetDoNotAllowZoneFills():
            for lab, l, ps in FILLS:
                if l not in layers: continue
                tested += 1
                a = inter(ps, outline)
                if a > A_EPS: hits.append(f"{lab} {LN[l]} fill {a / IU / IU:.4f} mm2")
        if z.GetDoNotAllowFootprints():
            for f in FPS:
                if f.GetReference() == owner: continue
                f.BuildCourtyardCaches()
                for side in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                    cy = f.GetCourtyard(side)
                    if cy.OutlineCount() and inter(cy, outline) > A_EPS:
                        hits.append(f"footprint {f.GetReference()} courtyard"); break
        forbidden = [k for k, v in forb.items() if v] + (["zone fill"] if z.GetDoNotAllowZoneFills() else []) \
                    + (["footprints"] if z.GetDoNotAllowFootprints() else [])
        check(f"rule area {zname}: no forbidden copper inside ({'/'.join(forbidden) or 'nothing forbidden'}; "
              f"{'/'.join(LN[l] for l in layers)})", not hits and bool(layers),
              f"{tested} candidate item-layers near it, {len(hits)} inside {hits[:4]}")

# ---------------- summary ----------------
fails = [(n, d) for ok, n, d in results if not ok]
print("\n" + "=" * 72)
print(f"  {len(results)-len(fails)} passed, {len(fails)} failed, of {len(results)} checks"
      + (f"  ({len(warns)} informational WARN/SKIP lines)" if warns else ""))
for n, d in fails: print(f"    FAIL  {n}" + (f", {d}" if d else ""))
for tag, n, d in warns: print(f"    {tag}  {n}")
if not ARGS.gate:
    print("  NOT A GATE RUN: " + ("ERC was not executed (use --gate)" if RUN_DRC else "DRC and ERC were not executed (use --gate)"))
print("=" * 72)
sys.exit(1 if fails else 0)
