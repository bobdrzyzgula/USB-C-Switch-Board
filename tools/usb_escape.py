#!/usr/bin/env python3
# Hand-placed escape routing for the two USB-C receptacles, whose 0.5 mm pad
# pitch is too fine for the grid router.  Written by Claude at Bob
# Drzyzgula's direction.  MIT license.
#
#   python3 tools/usb_escape.py [board.kicad_pcb]
#
# Pad order along J1 (top to bottom): GND, VBUS, SBU2 (unused), CC1,
# D- (B7), D+ (A6), D- (A7), D+ (B6), SBU1 (unused), CC2, VBUS, GND.  The two
# D- pads are joined on F.Cu by a loop that runs round A6; A6 drops through a
# via inside the loop and meets B6 on B.Cu.  CC1 steps into the unused SBU2
# lane, B6 into the unused SBU1 lane.  The VBUS pads go straight to vias and
# are joined on B.Cu.  J2 is the same pattern turned 180 degrees about the
# point midway between the connectors (which is how J2 sits relative to J1).
# Coordinates are board-relative (top-left corner = 0, 0), as in make_pcb.py.
import os, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), 'usb_c_switch.kicad_pcb')
MM, TOMM = pcbnew.FromMM, pcbnew.ToMM
W, H = 44.0, 26.0
VIA_D, VIA_DRILL = 0.6, 0.3

b = pcbnew.LoadBoard(PCB)
if any(t.IsLocked() for t in b.GetTracks()):
    print('escape routing already present'); sys.exit(0)
J = {f.GetReference(): f for f in b.GetFootprints()}
# board corner from the outline
ex = [TOMM(p.x) for g in b.GetDrawings() if g.GetLayer() == pcbnew.Edge_Cuts for p in (g.GetStart(), g.GetEnd())]
ey = [TOMM(p.y) for g in b.GetDrawings() if g.GetLayer() == pcbnew.Edge_Cuts for p in (g.GetStart(), g.GetEnd())]
OX, OY = min(ex), min(ey)

def padxy(ref, num):
    for p in J[ref].Pads():
        if p.GetNumber() == num:
            return TOMM(p.GetPosition().x) - OX, TOMM(p.GetPosition().y) - OY

# J1 geometry, relative to its A6 pad centre (x0, y0); pads every 0.5 mm in y
x0, y0 = padxy('J1', 'A6')
xe = x0 + 0.725                                   # inner end of the pads
def j1(dx, dy): return (x0 + dx, y0 + dy)         # dx from pad centre, dy from A6

T, V = [], []      # (net, layer, width, p1, p2), (net, p)
F, B = pcbnew.F_Cu, pcbnew.B_Cu
e = xe - x0                                        # 0.725
# VBUS: both pads to vias, joined on B.Cu, and a B.Cu lead toward U1
T += [('VBUS', F, 0.4, j1(0, -2.2), j1(e + 0.53, -2.3)), ('VBUS', F, 0.4, j1(0, 2.7), j1(e + 0.53, 2.8))]
V += [('VBUS', j1(e + 0.53, -2.3)), ('VBUS', j1(e + 0.53, 2.8))]
T += [('VBUS', B, 0.4, j1(e + 0.53, -2.3), j1(e + 0.53, 2.8)), ('VBUS', B, 0.4, j1(e + 0.53, -2.3), j1(e + 2.1, -2.55))]
# CC1: into the SBU2 lane, then on toward R1
T += [('CC1', F, 0.2, j1(0, -1.0), j1(e + 0.18, -1.0)), ('CC1', F, 0.2, j1(e + 0.18, -1.0), j1(e + 0.68, -1.5)),
      ('CC1', F, 0.2, j1(e + 0.68, -1.5), j1(e + 1.6, -1.5))]
# D- loop: B7 up and over, A7 down and under, joined at the right
T += [('DM', F, 0.2, j1(0, -0.5), j1(e + 0.28, -0.5)), ('DM', F, 0.2, j1(e + 0.28, -0.5), j1(e + 0.68, -0.9)),
      ('DM', F, 0.2, j1(e + 0.68, -0.9), j1(e + 2.08, -0.9)),
      ('DM', F, 0.2, j1(0, 0.5), j1(e + 0.28, 0.5)), ('DM', F, 0.2, j1(e + 0.28, 0.5), j1(e + 0.68, 0.9)),
      ('DM', F, 0.2, j1(e + 0.68, 0.9), j1(e + 2.08, 0.9)),
      ('DM', F, 0.2, j1(e + 2.08, -0.9), j1(e + 2.08, 0.9))]
# D+: A6 to a via inside the loop; B6 into the SBU1 lane and to a via; B.Cu between
T += [('DP', F, 0.2, j1(0, 0), j1(e + 0.68, 0)), ('DP', F, 0.2, j1(0, 1.0), j1(e + 0.08, 1.0)),
      ('DP', F, 0.2, j1(e + 0.08, 1.0), j1(e + 0.58, 1.5)), ('DP', F, 0.2, j1(e + 0.58, 1.5), j1(e + 2.88, 1.5)),
      ('DP', B, 0.2, j1(e + 1.28, 0), j1(e + 3.38, 1.5))]
V += [('DP', j1(e + 1.28, 0)), ('DP', j1(e + 3.38, 1.5))]
T += [('DP', F, 0.2, j1(e + 0.68, 0), j1(e + 1.28, 0)), ('DP', F, 0.2, j1(e + 2.88, 1.5), j1(e + 3.38, 1.5))]
# CC2: straight, then down past the lower VBUS via, toward R2
T += [('CC2', F, 0.2, j1(0, 2.0), j1(e + 1.08, 2.0)), ('CC2', F, 0.2, j1(e + 1.08, 2.0), j1(e + 1.58, 2.5)),
      ('CC2', F, 0.2, j1(e + 1.58, 2.5), j1(e + 2.2, 2.5))]

NETS = {'J1': {'VBUS': 'VBUS_IN', 'CC1': 'CC1_IN', 'CC2': 'CC2_IN', 'DM': 'DM_HOST', 'DP': 'DP_HOST'},
        'J2': {'VBUS': 'VBUS_OUT', 'CC1': 'CC1_OUT', 'CC2': 'CC2_OUT', 'DM': 'DM_DEV', 'DP': 'DP_DEV'}}

# J1 -> J2: 180 degrees about the point midway between the two connectors
CX = (TOMM(J['J1'].GetPosition().x) + TOMM(J['J2'].GetPosition().x)) / 2 - OX
CY = (TOMM(J['J1'].GetPosition().y) + TOMM(J['J2'].GetPosition().y)) / 2 - OY
def turn(p):
    return (2 * CX - p[0], 2 * CY - p[1])

# sanity: J2's pads really are J1's turned 180 degrees
for num in ('A1', 'A4', 'A5', 'A6', 'A7', 'B5', 'B6', 'B7'):
    a, c = turn(padxy('J1', num)), padxy('J2', num)
    assert abs(a[0] - c[0]) < 0.01 and abs(a[1] - c[1]) < 0.01, (num, a, c)

def P(p): return pcbnew.VECTOR2I(MM(OX + p[0]), MM(OY + p[1]))
for ref, f in (('J1', lambda p: p), ('J2', turn)):
    for net, L, w, p1, p2 in T:
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(f(p1))); t.SetEnd(P(f(p2))); t.SetWidth(MM(w)); t.SetLayer(L)
        t.SetNet(b.FindNet(NETS[ref][net])); t.SetLocked(True); b.Add(t)
    for net, p in V:
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(f(p))); v.SetWidth(MM(VIA_D)); v.SetDrill(MM(VIA_DRILL))
        v.SetNet(b.FindNet(NETS[ref][net])); v.SetLayerPair(F, B); v.SetLocked(True); b.Add(v)
pcbnew.SaveBoard(PCB, b)
print('USB-C escape routing added')
