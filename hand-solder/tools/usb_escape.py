#!/usr/bin/env python3
# Hand-placed routing at the two through-hole GCT USB4085 receptacles, whose
# 0.85 mm pin grid is too tight for the grid router.  Written by Claude at
# Bob Drzyzgula's direction.  MIT license.
#
#   python3 tools/usb_escape.py [board.kicad_pcb]
#
# Footprint coordinates (origin at pin A1, mouth toward +Y): row A at y = 0,
# row B at y = 1.35, both on 0.85 mm pitch.  Every row-B pin sits next to the
# row-A pin it pairs with, so:
#   VBUS  A4-B9 and A9-B4, GND A1-B12 and A12-B1: short F.Cu links
#   D+    A6-B6: F.Cu diagonal          D-  A7-B7: B.Cu diagonal (they cross)
#   CC2   B5 has no partner; it leaves on B.Cu under the connector, between
#         the shell legs, and comes back round the side
# Row-A pins then get straight stubs toward the board interior, where the
# grid router picks them up.  KEEPOUT_LOCAL is the area the router must keep
# out of (the connector's courtyard).
import os, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), 'usb_c_switch_hs.kicad_pcb')
MM, TOMM = pcbnew.FromMM, pcbnew.ToMM
VIA_D, VIA_DRILL = 0.6, 0.3
KEEPOUT_LOCAL = (-2.3, -1.06, 8.25, 9.11)
STUB = -1.8                         # row-A stubs end here (y, footprint coordinates)

NETS = {'J1': {'VBUS': 'VBUS_IN', 'CC1': 'CC1_IN', 'CC2': 'CC2_IN', 'DM': 'DM_HOST', 'DP': 'DP_HOST', 'GND': 'GND'},
        'J2': {'VBUS': 'VBUS_OUT', 'CC1': 'CC1_OUT', 'CC2': 'CC2_OUT', 'DM': 'DM_DEV', 'DP': 'DP_DEV', 'GND': 'GND'}}
F, B = pcbnew.F_Cu, pcbnew.B_Cu
T = [
    ('GND', F, 0.3, (0, 0), (0, 1.35)), ('GND', F, 0.3, (5.95, 0), (5.95, 1.35)),
    ('VBUS', F, 0.4, (0.85, 0), (0.85, 1.35)), ('VBUS', F, 0.4, (5.1, 0), (5.1, 1.35)),
    ('DP', F, 0.2, (2.55, 0), (3.4, 1.35)),
    ('DM', B, 0.2, (3.4, 0), (2.55, 1.35)),
    ('CC2', B, 0.2, (4.25, 1.35), (4.25, 2.85)), ('CC2', B, 0.2, (4.25, 2.85), (8.9, 2.85)),
    ('CC2', B, 0.2, (8.9, 2.85), (8.9, STUB)),
    ('VBUS', F, 0.4, (0.85, 0), (0.85, STUB)), ('CC1', F, 0.2, (1.7, 0), (1.7, STUB)),
    ('DP', F, 0.2, (2.55, 0), (2.55, STUB)), ('DM', F, 0.2, (3.4, 0), (3.4, STUB)),
    ('VBUS', F, 0.4, (5.1, 0), (5.1, STUB)),
]

def frame(fp):
    """footprint (x, y) -> board mm, from the pads themselves"""
    pos = {p.GetNumber(): (TOMM(p.GetPosition().x), TOMM(p.GetPosition().y)) for p in fp.Pads()}
    o, ax, by = pos['A1'], pos['A12'], pos['B12']
    ux = ((ax[0] - o[0]) / 5.95, (ax[1] - o[1]) / 5.95)
    uy = ((by[0] - o[0]) / 1.35, (by[1] - o[1]) / 1.35)
    return lambda p: (o[0] + p[0] * ux[0] + p[1] * uy[0], o[1] + p[0] * ux[1] + p[1] * uy[1])

def keepouts(board):
    """board-coordinate boxes (x0, y0, x1, y1) the router keeps out of"""
    out = []
    for fp in board.GetFootprints():
        if fp.GetReference() in NETS:
            f = frame(fp); x0, y0, x1, y1 = KEEPOUT_LOCAL
            c = [f(p) for p in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
            out.append((min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c)))
    return out

if __name__ == '__main__':
    b = pcbnew.LoadBoard(PCB)
    if any(t.IsLocked() for t in b.GetTracks()):
        print('escape routing already present'); sys.exit(0)
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref not in NETS: continue
        f = frame(fp)
        P = lambda p: pcbnew.VECTOR2I(MM(f(p)[0]), MM(f(p)[1]))
        for net, L, w, p1, p2 in T:
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(p1)); t.SetEnd(P(p2)); t.SetWidth(MM(w)); t.SetLayer(L)
            t.SetNet(b.FindNet(NETS[ref][net])); t.SetLocked(True); b.Add(t)
    pcbnew.SaveBoard(PCB, b)
    print('USB-C escape routing added')
