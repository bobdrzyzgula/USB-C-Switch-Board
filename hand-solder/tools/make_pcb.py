#!/usr/bin/env python3
# Builds usb_c_switch_hs.kicad_pcb (the hand-soldered version) from the schematic generator: loads each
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
OUT = os.path.join(PROJ, 'usb_c_switch_hs.kicad_pcb')
SYSFP = '/usr/share/kicad/footprints/'

spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'make_schematic.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
comps = [c for c in m.sch.comps if not c[0].startswith('#')]

W, H = 52.0, 30.0                      # board size, mm
OX, OY = (297 - W) / 2, (210 - H) / 2  # top-left corner on the A4 sheet
MM = pcbnew.FromMM
P = lambda x, y: pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
# a new board's page is A4 already
tb = board.GetTitleBlock()
tb.SetTitle('USB-C inline switch (hand-soldered)'); tb.SetComment(0, 'Claude, for R. Drzyzgula.  MIT license.')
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
# USB4085: origin at pin A1, mouth toward local +Y, 8.61 mm in front of the
# pin row.  J2 is J1 turned 180 degrees about the point midway between them.
JD = 8.61
place('J1', JD, 7.0, 270)          # opening on the left edge: to the computer
place('J2', W - JD, 12.95, 90)     # opening on the right edge: to the device
place('SW1', 26.0, 25.7)           # actuator out over the bottom edge
place('U1', 26.0, 11.0)
place('C2', 21.6, 11.0, 90)        # 100 nF right at U1's IN
place('C1', 19.2, 11.0, 90)
place('C4', 30.4, 11.0, 90)        # 100 nF and 10 uF at OUT
place('C3', 32.8, 11.0, 90)
place('R5', 28.6, 15.4, 90)        # ILIM
place('R6', 23.4, 15.4, 90)        # EN pull-down
place('R1', 14.0, 5.2, 90)         # CC1/CC2 Rd beside J1
place('R2', 14.0, 16.6, 90)
place('R3', W - 14.0, 5.2, 90)     # CC1/CC2 Rp beside J2
place('R4', W - 14.0, 16.6, 90)
place('D1', 21.4, 3.0, 180)        # green ON
place('R7', 17.8, 3.0, 180)
place('D2', 30.6, 3.0, 0)          # red FAULT
place('R8', 34.2, 3.0, 0)
place('H1', 4.5, 25.5)
place('H2', W - 4.5, 25.5)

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

silk('USB-C SWITCH', 26.0, 20.0, 1.3, bold=True)
silk('PC', 5.0, 19.0, 1.2, bold=True)
silk('DEVICE', W - 6.0, 19.0, 1.2, bold=True)
silk('ON', 21.4, 5.0, 0.9)
silk('FAULT', 30.6, 5.0, 0.9)
silk('USB 2.0   5 V   1 A', 26.0, 18.0, 0.8)
BS = pcbnew.B_SilkS     # back: between the connectors
for k, line in enumerate(['USB-C inline switch', 'hand-soldered version', 'USB 2.0, 5 V, about 1 A',
                          'green LED = device connected', 'Claude, for R. Drzyzgula   MIT',
                          'github.com/bobdrzyzgula/', 'USB-C-Switch-Board']):
    silk(line, 26.0, 3.0 + 2.0 * k, 0.9, layer=BS)

# references that would collide with parts or other text: hide them (the fab
# layer and the assembly drawing still carry them)
# reference designators stay visible on this version as an assembly guide,
# except where a label already says what the part is or there's no room
for ref in ('H1', 'H2', 'SW1', 'D1', 'D2', 'C1', 'C2', 'C3', 'C4'):
    fps[ref].Reference().SetVisible(False)

for fp in fps.values():
    fp.Value().SetVisible(False)

pcbnew.SaveBoard(OUT, board)
print('wrote', OUT)
