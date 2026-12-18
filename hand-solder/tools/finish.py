#!/usr/bin/env python3
# Last step after routing: trims track ends that lead nowhere (bits of the
# hand-placed USB escape that run on past the point where the router joined
# them), refills the pours and prints the DRC summary.
# Written by Claude at Bob Drzyzgula's direction.  MIT license.
#
#   python3 tools/finish.py [board.kicad_pcb]
import os, re, sys, math, tempfile
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), 'usb_c_switch_hs.kicad_pcb')
MM, TOMM = pcbnew.FromMM, pcbnew.ToMM

b = pcbnew.LoadBoard(PCB)
def xy(p): return TOMM(p.x), TOMM(p.y)

def seg_dist(px, py, ax, ay, bx, by):
    L2 = (bx - ax) ** 2 + (by - ay) ** 2
    u = 0 if L2 == 0 else max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / L2))
    return math.hypot(ax + u * (bx - ax) - px, ay + u * (by - ay) - py), u

pads = [p for f in b.GetFootprints() for p in f.Pads()]
for _ in range(5):
    items = list(b.GetTracks())
    segs = [t for t in items if t.GetClass() == 'PCB_TRACK']
    vias = [t for t in items if t.GetClass() == 'PCB_VIA']
    changed = False
    for t in segs:
        net = t.GetNetname()
        a, c = xy(t.GetStart()), xy(t.GetEnd())
        w = TOMM(t.GetWidth())
        for end, other in ((a, c), (c, a)):
            def touches(px, py, r):
                return any(math.hypot(px - vx, py - vy) <= r for vx, vy in [xy(v.GetPosition()) for v in vias if v.GetNetname() == net])
            # anything of the same net at this end?
            # (the router ends a track wherever its copper meets the target's, so
            # allow for the track's own half-width)
            ok = any(p.GetNetname() == net and p.HitTest(pcbnew.VECTOR2I(MM(end[0]), MM(end[1])), MM(w / 2)) for p in pads)
            ok = ok or touches(end[0], end[1], 0.3 + w / 2)
            for o in segs:
                if o is t or o.GetNetname() != net: continue
                d, _ = seg_dist(end[0], end[1], *xy(o.GetStart()), *xy(o.GetEnd()))
                if d <= (TOMM(o.GetWidth()) + w) / 2: ok = True; break
            if ok: continue
            # dead end: pull it back to the nearest point where other copper meets this segment
            best = None
            pts = [xy(v.GetPosition()) for v in vias if v.GetNetname() == net]
            for o in segs:
                if o is not t and o.GetNetname() == net: pts += [xy(o.GetStart()), xy(o.GetEnd())]
            for px, py in pts:
                d, u = seg_dist(px, py, other[0], other[1], end[0], end[1])
                if d <= w and 0 < u < 1 and (best is None or u > best[0]):
                    best = (u, other[0] + u * (end[0] - other[0]), other[1] + u * (end[1] - other[1]))
            if best:
                q = pcbnew.VECTOR2I(MM(best[1]), MM(best[2]))
                (t.SetStart if end == a else t.SetEnd)(q)
                print(f'trimmed a dead end on {net} back to ({best[1]:.2f}, {best[2]:.2f})')
            else:
                b.Remove(t); print(f'removed a dead-end piece of {net}')
                pcbnew.SaveBoard(PCB, b)               # the board's track list is stale after a
                os.execv(sys.executable, [sys.executable] + sys.argv)   # removal: start afresh
            changed = True
            break
        if changed: break
    if not changed: break

# footprint silkscreen that runs past the board edge (the USB-C outlines) is cut back
ex = [TOMM(p.x) for g in b.GetDrawings() if g.GetLayer() == pcbnew.Edge_Cuts for p in (g.GetStart(), g.GetEnd())]
ey = [TOMM(p.y) for g in b.GetDrawings() if g.GetLayer() == pcbnew.Edge_Cuts for p in (g.GetStart(), g.GetEnd())]
X0, X1, Y0, Y1 = min(ex) + 0.3, max(ex) - 0.3, min(ey) + 0.3, max(ey) - 0.3
for f in b.GetFootprints():
    for g in list(f.GraphicalItems()):
        if g.GetLayer() != pcbnew.F_SilkS or g.GetClass() not in ('FP_SHAPE', 'MGRAPHIC'): continue
        (x1, y1), (x2, y2) = xy(g.GetStart()), xy(g.GetEnd())
        if all(X0 <= x <= X1 and Y0 <= y <= Y1 for x, y in ((x1, y1), (x2, y2))): continue
        # clip the segment to the board
        def clip(xa, ya, xb, yb):
            t0, t1 = 0.0, 1.0
            for p_, q_ in ((-(xb - xa), xa - X0), (xb - xa, X1 - xa), (-(yb - ya), ya - Y0), (yb - ya, Y1 - ya)):
                if p_ == 0:
                    if q_ < 0: return None
                    continue
                r = q_ / p_
                if p_ < 0: t0 = max(t0, r)
                else: t1 = min(t1, r)
            return None if t0 >= t1 else (xa + t0 * (xb - xa), ya + t0 * (yb - ya), xa + t1 * (xb - xa), ya + t1 * (yb - ya))
        c = clip(x1, y1, x2, y2)
        if c is None or ((c[2] - c[0]) ** 2 + (c[3] - c[1]) ** 2) < 0.04:
            g.SetLayer(pcbnew.F_Fab)          # wholly off the board: keep it on the fab layer only
        else:
            g.SetStart(pcbnew.VECTOR2I(MM(c[0]), MM(c[1]))); g.SetEnd(pcbnew.VECTOR2I(MM(c[2]), MM(c[3])))
            if hasattr(g, 'SetLocalCoord'): g.SetLocalCoord()

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
rpt = tempfile.mktemp(suffix='.rpt')
pcbnew.WriteDRCReport(b, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
pcbnew.SaveBoard(PCB, b)
t = open(rpt).read(); os.remove(rpt)
for line in t.splitlines():
    if line.startswith('** Found'): print(line)
for kind in sorted(set(re.findall(r'^\[(\w+)\]', t, re.M))):
    print(f'{len(re.findall(r"^\[" + kind + r"\]", t, re.M)):4d} {kind}')
