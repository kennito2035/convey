"""CONVEY: TVS in-line check for the 19 patient lines, built on a copper-graph tracer.

usage: "C:/Program Files/KiCad/10.0/bin/python.exe" check_tvs_inline.py [board.kicad_pcb] [--lengths]

Run it with KiCad's Python (it needs pcbnew). Default board: CONVEY.kicad_pcb beside this script.
Every patient line (16 electrode inputs, BIAS, SRB1, SRB2) must run from its connector pin through
its TVS pad and only then to its series resistor, so a transient arriving from the electrode reaches
the clamp before it reaches the resistor and the ADS1299 input.

For each patient line it builds the copper graph of the net (track segments split at every node
that lies on them, vias joining all copper layers, pads joined to every track node inside their
copper shape on their own layers) and takes the path from the connector pin to the series
resistor pad. It prints:
  connector pin, TVS pad, resistor pad,
  ORDER  = 'C-T-R' when the TVS attaches to that path strictly before the resistor pad
           (connector, then TVS, then resistor), 'C-R-T' when it attaches at the resistor pad,
           'T@C' when it sits on a separate branch from the connector pin itself,
           'NO-PATH' when connector and resistor are not connected by tracks,
  STUB   = copper length (mm) from the TVS pad centre to the nearest node of that path
           (0.000 = the path runs through the TVS pad itself),
  C->T, T->R = path length from the connector pin to the TVS attach point and on to the resistor,
  LOOPS  = independent loops in the net's track graph (0 expected; a loop makes the path ambiguous).
Then, for D1 to D5, the copper length (mm) from TVS pin 2 (AVSS) centre to the nearest AVSS via
centre along AVSS tracks, and whether that via sits in a filled AVSS plane area.
Exit code 1 if any line is not C-T-R, any stub exceeds 1.0 mm, any ground via is further than
1.0 mm or is not in a filled AVSS plane; else 0.
--lengths also prints, per channel, the routed length connector -> resistor (ELEC net) and
resistor -> U1 pin (IN net) for P and N and the P/N mismatch.
Reads the board only; never writes anything."""
import os, sys, math, heapq, collections
import pcbnew

STUB_MAX = 1.0
GND_MAX = 1.0
TOL = 0.0015          # mm: node-on-segment tolerance
LAYERS = {pcbnew.F_Cu: 'F.Cu', pcbnew.In1_Cu: 'In1.Cu', pcbnew.In2_Cu: 'In2.Cu', pcbnew.B_Cu: 'B.Cu'}


def mm(v):
    return v / 1e6


# (net, connector pad, TVS pad, resistor pad)
LINES = []
_J2 = {1: '1P', 2: '1N', 3: '2P', 4: '2N', 5: '3P', 6: '3N', 7: '4P', 8: '4N', 9: '5P', 10: '5N',
       11: '6P', 12: '6N', 13: '7P', 14: '7N', 15: '8P', 16: '8N'}
_TVS = {'1P': 'D1.1', '1N': 'D1.3', '2P': 'D1.4', '2N': 'D1.6', '3P': 'D2.1', '3N': 'D2.3', '4P': 'D2.4',
        '4N': 'D2.6', '5P': 'D3.1', '5N': 'D3.3', '6P': 'D3.4', '6N': 'D3.6', '7P': 'D4.1', '7N': 'D4.3',
        '8P': 'D4.4', '8N': 'D4.6'}
for pin, ch in sorted(_J2.items()):
    LINES.append(('ELEC_' + ch, 'J2.%d' % pin, _TVS[ch], 'R%d.1' % pin))
LINES += [('BIAS_ELEC', 'J3.1', 'D5.1', 'R18.2'), ('SRB1_ELEC', 'J4.1', 'D5.3', 'R19.2'),
          ('SRB2_ELEC', 'J4.2', 'D5.4', 'R20.2')]


class Net:
    """Copper graph of one net (tracks, vias, pads; zones are ignored on purpose)."""

    def __init__(self, board, name):
        self.name = name
        segs, self.vias, self.pads = [], [], {}
        for t in board.GetTracks():
            if t.GetNetname() != name:
                continue
            if t.GetClass() == 'PCB_VIA':
                p = t.GetPosition()
                self.vias.append((mm(p.x), mm(p.y), t))
            else:
                if t.GetLayer() not in LAYERS:
                    continue
                s, e = t.GetStart(), t.GetEnd()
                segs.append((t.GetLayer(), (mm(s.x), mm(s.y)), (mm(e.x), mm(e.y)), mm(t.GetWidth())))
        for f in board.GetFootprints():
            for q in f.Pads():
                if q.GetNetname() == name:
                    self.pads['%s.%s' % (f.GetReference(), q.GetNumber())] = q
        self.nseg_raw = len(segs)
        G = collections.defaultdict(list)
        self.edges = 0
        self.real = set()        # track pieces between exact nodes (for the loop count)

        def key(L, p):
            return (L, round(p[0], 4), round(p[1], 4))

        def add(u, v, w):
            if u == v:
                return
            G[u].append((v, w)); G[v].append((u, w)); self.edges += 1

        def proj(p, a, c):
            dx, dy = c[0] - a[0], c[1] - a[1]
            L2 = dx * dx + dy * dy
            if L2 == 0:
                return 0.0, a, math.dist(p, a)
            u = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
            q = (a[0] + u * dx, a[1] + u * dy)
            return u, q, math.dist(p, q)
        # probe points per layer: segment ends, via centres (with via radius), pad centres
        probes = collections.defaultdict(list)          # L -> [(point, reach)]
        for L, a, c, w in segs:
            probes[L].append((a, 0.0)); probes[L].append((c, 0.0))
        for x, y, v in self.vias:
            for L in LAYERS:
                probes[L].append(((x, y), mm(v.GetFrontWidth()) / 2))
        for q in self.pads.values():
            p = q.GetPosition(); px, py = mm(p.x), mm(p.y)
            for L in LAYERS:
                if q.IsOnLayer(L):
                    probes[L].append(((px, py), 0.0))
            # a segment crossing pad copper without a node inside it still connects: probe it at
            # the point nearest the pad centre when that point lies inside the pad
            for L, a, c, w in segs:
                if not q.IsOnLayer(L):
                    continue
                u, pr, d = proj((px, py), a, c)
                if 1e-6 < u < 1 - 1e-6 and q.HitTest(pcbnew.VECTOR2I(int(round(pr[0] * 1e6)), int(round(pr[1] * 1e6)))):
                    probes[L].append((pr, 0.0))
        # split every segment where a probe point touches its copper (distance to the centre
        # line within half the width plus the probe's own reach); a probe off the centre line
        # (overlapping copper, a track end slightly off another track) is joined to its
        # projection with an edge of that length
        for L, a, c, w in segs:
            inner = []
            for p, reach in probes[L]:
                u, q, d = proj(p, a, c)
                if d > w / 2 + reach + 1e-6:
                    continue
                if 1e-6 < u < 1 - 1e-6 and math.dist(q, a) > TOL and math.dist(q, c) > TOL:
                    inner.append((u, q))
                    if d > TOL:
                        add(key(L, p), key(L, q), d)
                elif math.dist(p, a) > TOL and math.dist(p, c) > TOL:
                    e = a if math.dist(p, a) <= math.dist(p, c) else c
                    add(key(L, p), key(L, e), math.dist(p, e))
            chain = [a] + [q for _, q in sorted(inner)] + [c]
            for p1, p2 in zip(chain[:-1], chain[1:]):
                if math.dist(p1, p2) > 1e-9:
                    add(key(L, p1), key(L, p2), math.dist(p1, p2))
                    self.real.add(frozenset((key(L, p1), key(L, p2))))
        for x, y, _ in self.vias:
            ks = [key(L, (x, y)) for L in LAYERS]
            for k1, k2 in zip(ks[:-1], ks[1:]):
                add(k1, k2, 0.0)
                self.real.add(frozenset((k1, k2)))
        # coincident nodes (rounding) on one layer
        bylayer = collections.defaultdict(list)
        for k in list(G):
            bylayer[k[0]].append(k)
        for L, ks in bylayer.items():
            ks.sort(key=lambda k: k[1])
            for i in range(len(ks)):
                for j in range(i + 1, len(ks)):
                    if ks[j][1] - ks[i][1] > 0.003:
                        break
                    if abs(ks[j][2] - ks[i][2]) <= 0.003:
                        add(ks[i], ks[j], 0.0)
        # pads: join every node of this net inside the pad copper on the pad's layers
        for name, q in self.pads.items():
            pn = ('PAD', name)
            G[pn]
            c = q.GetPosition(); cx, cy = mm(c.x), mm(c.y)
            for k in list(G):
                if k[0] == 'PAD' or not q.IsOnLayer(k[0]):
                    continue
                v = pcbnew.VECTOR2I(int(round(k[1] * 1e6)), int(round(k[2] * 1e6)))
                if q.HitTest(v):
                    add(pn, k, math.hypot(k[1] - cx, k[2] - cy))
        self.G = G
        # independent loops = E - V + components, counted on track pieces between exact nodes and
        # via stacks only (pads and overlap ties excluded: a pad joined to two nodes inside it is
        # not a routing loop)
        sub = collections.defaultdict(set)
        for e in self.real:
            u, v = tuple(e)
            sub[u].add(v); sub[v].add(u)
        E = len(self.real)
        seen, comps = set(), 0
        for k in sub:
            if k in seen:
                continue
            comps += 1
            st = [k]; seen.add(k)
            while st:
                u = st.pop()
                for v in sub[u]:
                    if v not in seen:
                        seen.add(v); st.append(v)
        # zero-length via stacks add len(LAYERS)-1 edges per via, which are not loops
        self.loops = E - len(sub) + comps

    def dijkstra(self, src):
        D = {src: 0.0}; P = {}
        h = [(0.0, 0, src)]; n = 1
        while h:
            d, _, u = heapq.heappop(h)
            if d > D[u]:
                continue
            for v, w in self.G.get(u, []):
                # pads are passable: copper entering a pad and leaving it again runs through
                # the pad (cost = distance to the pad centre and out again)
                nd = d + w
                if nd < D.get(v, 1e18):
                    D[v] = nd; P[v] = u
                    heapq.heappush(h, (nd, n, v)); n += 1
        return D, P

    def path(self, a, b):
        D, P = self.dijkstra(('PAD', a))
        t = ('PAD', b)
        if t not in D:
            return None, None
        out = [t]
        while out[-1] != ('PAD', a):
            out.append(P[out[-1]])
        out.reverse()
        return out, D

    def length(self, a, b):
        p, D = self.path(a, b)
        return None if p is None else D[('PAD', b)]


def check_line(board, net, conn, tvs, res):
    N = Net(board, net)
    for p in (conn, tvs, res):
        if p not in N.pads:
            return dict(net=net, conn=conn, tvs=tvs, res=res, order='NO-PAD %s' % p, stub=None, ct=None, tr=None, loops=N.loops)
    path, D = N.path(conn, res)
    if path is None:
        return dict(net=net, conn=conn, tvs=tvs, res=res, order='NO-PATH', stub=None, ct=None, tr=None, loops=N.loops)
    along = {}
    for k in path:
        along[k] = D[k]
    total = D[('PAD', res)]
    Dt, _ = N.dijkstra(('PAD', tvs))
    best = None
    for k in path:
        if k in Dt and (best is None or Dt[k] < best[0] - 1e-9 or (abs(Dt[k] - best[0]) <= 1e-9 and along[k] < along[best[1]])):
            best = (Dt[k], k)
    if best is None:
        return dict(net=net, conn=conn, tvs=tvs, res=res, order='TVS-OFF', stub=None, ct=None, tr=None, loops=N.loops)
    stub, att = best
    ct = along[att]
    tr = total - ct
    if ('PAD', tvs) in along:
        stub = 0.0
    if att == ('PAD', conn) and stub > 0:
        order = 'T@C'          # TVS on its own branch from the connector pin
    elif tr <= 1e-6 or att == ('PAD', res):
        order = 'C-R-T'        # TVS hangs off the resistor pad
    else:
        order = 'C-T-R'
    return dict(net=net, conn=conn, tvs=tvs, res=res, order=order, stub=stub, ct=ct, tr=tr, loops=N.loops)


def ground(board, ref):
    N = Net(board, 'AVSS')
    pad = '%s.2' % ref
    if pad not in N.pads:
        return None, None, False
    D, _ = N.dijkstra(('PAD', pad))
    best = None
    for x, y, v in N.vias:
        for L in LAYERS:
            k = (L, round(x, 4), round(y, 4))
            if k in D and (best is None or D[k] < best[0]):
                best = (D[k], (x, y), v)
    if best is None:
        return None, None, False
    d, (x, y), v = best
    inplane = False
    pos = pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6)))
    for z in board.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != 'AVSS':
            continue
        for L in LAYERS:
            if z.IsOnLayer(L) and z.HitTestFilledArea(L, pos):
                inplane = True
    return d, (x, y), inplane


def U1_pin(board, net):
    f = board.FindFootprintByReference('U1')
    for q in f.Pads():
        if q.GetNetname() == net:
            return 'U1.%s' % q.GetNumber()
    return None


def lengths(board):
    print('\nPer-channel routed lengths (mm): connector -> resistor (ELEC), resistor -> U1 pin (IN)')
    print('%-4s %9s %9s %7s   %9s %9s %7s' % ('ch', 'C->R P', 'C->R N', 'diff', 'R->U1 P', 'R->U1 N', 'diff'))
    rows = []
    for ch in range(1, 9):
        r = []
        for pol, pin, rr in (('P', 2 * ch - 1, 2 * ch - 1), ('N', 2 * ch, 2 * ch)):
            e = Net(board, 'ELEC_%d%s' % (ch, pol)).length('J2.%d' % pin, 'R%d.1' % rr)
            innet = 'IN%d%s' % (ch, pol)
            u = Net(board, innet).length('R%d.2' % rr, U1_pin(board, innet))
            r.append((e, u))
        (eP, uP), (eN, uN) = r
        f = lambda v: '%9.3f' % v if v is not None else '     None'
        de = abs(eP - eN) if None not in (eP, eN) else float('nan')
        du = abs(uP - uN) if None not in (uP, uN) else float('nan')
        print('%-4d %s %s %7.3f   %s %s %7.3f' % (ch, f(eP), f(eN), de, f(uP), f(uN), du))
        rows.append((ch, eP, eN, uP, uN))
    for net, a, b in (('BIAS_ELEC', 'J3.1', 'R18.2'), ('SRB1_ELEC', 'J4.1', 'R19.2'), ('SRB2_ELEC', 'J4.2', 'R20.2')):
        print('%-10s C->R %s' % (net, '%.3f' % Net(board, net).length(a, b) if Net(board, net).length(a, b) is not None else None))
    return rows


def main():
    path = next((a for a in sys.argv[1:] if a.endswith('.kicad_pcb')),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), 'CONVEY.kicad_pcb'))
    assert path, __doc__
    board = pcbnew.LoadBoard(path)
    assert board is not None, 'LoadBoard returned None'
    bad = []
    print('board:', path)
    print('%-10s %-6s %-6s %-6s %-7s %7s %8s %8s %5s' % ('net', 'conn', 'TVS', 'R', 'ORDER', 'STUB', 'C->T', 'T->R', 'LOOPS'))
    for net, conn, tvs, res in LINES:
        r = check_line(board, net, conn, tvs, res)
        ok = r['order'] == 'C-T-R' and r['stub'] is not None and r['stub'] <= STUB_MAX + 1e-9
        f = lambda v: '%8.3f' % v if v is not None else '    None'
        print('%-10s %-6s %-6s %-6s %-7s %7s %s %s %5d  %s' % (net, conn, tvs, res, r['order'],
              ('%7.3f' % r['stub']) if r['stub'] is not None else '   None', f(r['ct']), f(r['tr']), r['loops'],
              'ok' if ok else 'FAIL'))
        if not ok:
            bad.append(net)
    print('\nTVS pin 2 (AVSS) -> nearest AVSS via, copper length from pad centre to via centre:')
    for ref in ('D1', 'D2', 'D3', 'D4', 'D5'):
        d, xy, inplane = ground(board, ref)
        ok = d is not None and d <= GND_MAX + 1e-9 and inplane
        print('  %s.2 -> via %s : %s mm, in filled AVSS plane: %s  %s' % (ref, ('(%.4f, %.4f)' % xy) if xy else None,
              ('%.3f' % d) if d is not None else None, inplane, 'ok' if ok else 'FAIL'))
        if not ok:
            bad.append(ref + '.2')
    if '--lengths' in sys.argv:
        lengths(board)
    print('\nRESULT: %s' % ('PASS (19 of 19 lines in line, stubs <= %.1f mm, 5 of 5 ground vias <= %.1f mm)' % (STUB_MAX, GND_MAX)
                            if not bad else 'FAIL: ' + ', '.join(bad)))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
