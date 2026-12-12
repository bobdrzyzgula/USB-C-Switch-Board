#!/usr/bin/env python3
# Builds usb_c_switch.kicad_pcb from the schematic generator: loads each
# footprint, gives its pads their nets, places it, and draws the outline,
# ground pours and silkscreen.  Routing is done afterwards by
# tools/gridroute.py.  Written by Claude at Bob Drzyzgula's direction. MIT.
#
#   python3 tools/make_pcb.py          -> unrouted board
#
# Board coordinates below are relative to the board's top-left corner; the
# board is placed centred on an A4 sheet.
import os, sys, importlib.util
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
OUT = os.path.join(PROJ, 'usb_c_switch.kicad_pcb')
SYSFP = '/usr/share/kicad/footprints/'

spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'make_schematic.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
comps = [c for c in m.sch.comps if not c[0].startswith('#')]

W, H = 44.0, 26.0                      # board size, mm
OX, OY = (297 - W) / 2, (210 - H) / 2  # top-left corner on the A4 sheet
MM = pcbnew.FromMM
P = lambda x, y: pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
# a new board's page is A4 already
tb = board.GetTitleBlock()
tb.SetTitle('USB-C inline switch'); tb.SetComment(0, 'Claude, for R. Drzyzgula.  MIT license.')
ds = board.GetDesignSettings()
ds.SetAuxOrigin(P(0, 0)); ds.SetGridOrigin(P(0, 0))

nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]

def load(fpid):
    lib, name = fpid.split(':')
    path = os.path.join(PROJ, 'USB_switch.pretty') if lib == 'USB_switch' else SYSFP + lib + '.pretty'
    return pcbnew.FootprintLoad(path, name)

fps = {}
for ref, libid, value, pinnets, fpid, props in comps:
    fp = load(fpid)
    fp.SetReference(ref); fp.SetValue(value)
    fp.SetFPID(pcbnew.LIB_ID(*fpid.split(':')))
    for k, v in props.items():
        fp.SetProperty(k, v)
    board.Add(fp)
    for pad in fp.Pads():
        n = pinnets.get(pad.GetNumber())
        if n: pad.SetNet(net(n))
    fps[ref] = fp

def place(ref, x, y, rot=0):
    fp = fps[ref]
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(P(x, y))

# ------------------------------------------------------------------ placement
place('J1', 3.65, 9.0, 270)        # opening on the left edge: to the computer
place('J2', W - 3.65, 9.0, 90)     # opening on the right edge: to the device
place('SW1', 22.0, 21.7)           # actuator out over the bottom edge
place('U1', 22.0, 10.0)
place('C2', 18.6, 7.2, 90)         # 100 nF right at U1's IN
place('C1', 16.6, 7.2, 90)
place('C3', 25.6, 7.2, 90)
place('R5', 26.0, 12.4)            # ILIM
place('R6', 18.0, 12.4)            # EN pull-down
place('R1', 12.2, 5.6, 90)         # CC1/CC2 Rd beside J1
place('R2', 12.2, 12.4, 90)
place('R3', W - 12.2, 5.6, 90)         # CC1/CC2 Rp beside J2
place('R4', W - 12.2, 12.4, 90)
place('D1', 17.0, 2.4, 180)        # green ON
place('R7', 13.8, 2.4, 180)
place('D2', 27.0, 2.4, 0)          # red FAULT
place('R8', 30.2, 2.4, 0)
place('H1', 4.2, 21.8)
place('H2', W - 4.2, 21.8)

# ------------------------------------------------------------------ outline (2 mm corner radius)
def edge(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(x1, y1)); s.SetEnd(P(x2, y2))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
def arc(cx, cy, sx, sy):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(P(cx, cy)); s.SetStart(P(sx, sy)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
R = 2.0
edge(R, 0, W - R, 0); edge(W, R, W, H - R); edge(W - R, H, R, H); edge(0, H - R, 0, R)
arc(R, R, 0, R); arc(W - R, R, W - R, 0); arc(W - R, H - R, W, H - R); arc(R, H - R, R, H)

# ------------------------------------------------------------------ ground pours, both layers
def pour(layer):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(net('GND'))
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
        ol.Append(MM(OX + x), MM(OY + y))
    z.SetLocalClearance(MM(0.25)); z.SetMinThickness(MM(0.2))
    z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.4))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)   # SMD pads solid, through-hole pads relieved for hand soldering
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)
pour(pcbnew.F_Cu); pour(pcbnew.B_Cu)

# ------------------------------------------------------------------ silkscreen
def silk(text, x, y, size=1.0, rot=0, layer=pcbnew.F_SilkS, bold=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(text); t.SetPosition(P(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(rot); t.SetLayer(layer)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    board.Add(t)

silk('USB-C SWITCH', 22.0, 16.3, 1.3, bold=True)
silk('PC', 9.2, 17.0, 1.2, bold=True)
silk('DEVICE', 34.0, 17.0, 1.2, bold=True)
silk('ON', 17.0, 4.4, 0.9)
silk('FAULT', 27.0, 4.4, 0.9)
silk('USB 2.0   5 V   1 A', 22.0, 14.4, 0.8)
BS = pcbnew.B_SilkS     # back: kept between the connectors' shell pads
for k, line in enumerate(['USB-C inline switch', 'USB 2.0, 5 V, about 1 A', 'green LED = device connected',
                          'Claude, for R. Drzyzgula   MIT', 'github.com/bobdrzyzgula/', 'USB-C-Switch-Board']):
    silk(line, 22.0, 5.2 + 2.0 * k, 0.9, layer=BS)

# references that would collide with parts or other text: hide them (the fab
# layer and the assembly drawing still carry them)
for ref in ('R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'C1', 'C2', 'C3', 'D1', 'D2', 'U1', 'H1', 'H2', 'J1', 'J2', 'SW1'):
    fps[ref].Reference().SetVisible(False)

for fp in fps.values():
    fp.Value().SetVisible(False)

pcbnew.SaveBoard(OUT, board)
print('wrote', OUT)
