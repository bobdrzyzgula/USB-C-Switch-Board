# USB-C Switch Board

A small inline switch for the bench: plug the computer into one USB-C port
and the board you are working on into the other, and one slide switch
connects or fully disconnects the two. It saves wear on a dev board's USB
connector, which otherwise gets plugged and unplugged all day.

The board is 44 × 26 mm, two layers, and assembled by JLCPCB except for the
switch, which you solder yourself.

Status: designed; not yet built or tested.

A version for hand soldering, with through-hole USB-C connectors, a Diodes
AP22653 power switch and 0805 parts from DigiKey, is in
[`hand-solder/`](hand-solder/README.md).

Written by Claude at R. Drzyzgula's direction. MIT license.

## What it does

| Side | Connector | What it looks like to the other end |
|---|---|---|
| **PC** (left) | J1, USB-C | A plain USB device. 5.1k Rd on both CC pins asks the computer for ordinary 5 V. No USB PD is negotiated. |
| **DEVICE** (right) | J2, USB-C | A plain USB host port offering default USB power. 56k Rp on both CC pins, fed from the switched 5 V. |

When the switch is **on**:

- D+ and D− pass straight through the switch contacts.
- 5 V passes through U1, a TI TPS2553 current-limited power switch. It soft-starts the load, limits the current to about 1 A, and blocks current flowing backward from the device side.
- The green **ON** LED is lit.

When the switch is **off**:

- D+ and D− are broken mechanically.
- U1 is turned off, so the device side has no 5 V. Its CC pull-ups then have nothing to pull up to, so a USB-C device sees nothing attached at all.

The red **FAULT** LED lights if U1 shuts down for overcurrent or overheating. U1 retries by itself once the fault clears.

### Which way is on?

The board isn't marked ON/OFF at the switch. I couldn't tell from E-Switch's
drawing which actuator position joins which throw, and a wrong label would be
worse than none. The green LED tells you: lit means connected. Once you know,
you can mark the board.

## Using it safely

- **Put a computer, or a plain 5 V USB supply, on the PC side.** Don't use a "fast charger" (Quick Charge and similar). Those chargers raise VBUS to 9 V or more when the device signals them over D+/D−. This board passes D+/D− straight through, so a device could ask for that. The TPS2553's absolute maximum is 7 V, and a higher voltage would damage it and could reach the device. USB-C PD chargers are safe: the board never negotiates PD, so they stay at 5 V.
- **Direction matters.** The PC side is the input. U1's reverse blocking protects the computer if something on the device side back-feeds 5 V, but the board is meant to be used one way round.
- **USB 2.0 only.** The USB-C SuperSpeed pairs aren't connected. Full speed (12 Mbit/s, the Pico's speed) is the intended use. High speed (480 Mbit/s) will probably work through the switch contacts, but it isn't guaranteed.
- **About 1 A.** R5 (27k) sets U1's limit to roughly 0.96 A. Per TI's data sheet, 26.1k gives 0.91 to 1.08 A. The device side advertises default USB power, so a well-behaved device won't try to draw more than 500 mA.
- **There's no ESD protection on the board.** It relies on the computer and the device, as any cable does.

## Parts

JLCPCB assembles everything except SW1 (`bom_jlcpcb.csv` lists the LCSC numbers). Only U1 and the USB-C receptacles are JLCPCB "extended" parts:

| Ref | Part | LCSC |
|---|---|---|
| J1, J2 | USB-C receptacle, HRO TYPE-C-31-M-12 (16-pin, USB 2.0) | C165948 |
| U1 | TI TPS2553DBVR, current-limited USB power switch, SOT-23-6 | C55266 |
| R1, R2 | 5.1k 0603 (Rd, PC side) | C23186 |
| R3, R4 | 56k 0603 (Rp, device side) | C23206 |
| R5 | 27k 1% 0603 (current limit) | C22967 |
| R6 | 100k 0603 (holds U1 off while the switch moves) | C25803 |
| R7, R8 | 1k 0603 (LEDs) | C21190 |
| C1, C3 | 1 µF 0603 | C15849 |
| C2 | 100 nF 0603 | C14663 |
| D1 | green LED 0805 (ON), KENTO KT-0805G, a JLCPCB basic part | C2297 |
| D2 | red LED 0603 (FAULT) | C2286 |

**Solder yourself:** SW1, an **E-Switch EG4208A** (4PDT slide, right angle, 6 mm actuator; DigiKey EG1949-ND). The EG4208 is the same switch with a 4 mm actuator and fits the same holes.

### The switch and its footprint

The footprint, `USB_switch:SW_E-Switch_EG4208A_4PDT_Angled`, is drawn from the
P.C. MOUNTING drawing in E-Switch's data sheet:

- twelve 0.8 mm holes on a 2.0 mm pitch, in two rows 2.5 mm apart;
- 1.25 mm holes for the metal bracket, 13.2 mm apart along the switch and 5.6 mm across it.

The drawing puts the bracket legs at two diagonally opposite corners. The
footprint has bracket holes at all four corners, so the switch fits whichever
diagonal it uses. The two unused holes stay empty. All four are grounded.

With a switch in hand, it's worth checking it against a 1:1 print of the
footprint before ordering boards.

The actuator overhangs the bottom edge of the board by about 5 mm.

How the poles are used:

| Pole | Common | On | Off |
|---|---|---|---|
| 1 | 2: D+ from the PC | 3: D+ to the device | 1: open |
| 3 | 8: D− from the PC | 9: D− to the device | 7: open |
| 4 | 11: U1 enable | 12: 5 V from the PC | 10: ground |
| 2 | 5 (spare) | 4 | 6 |

The switch's contacts are rated 200 mA. Nothing that passes through them comes
close: the data lines, and U1's enable input, carry a few milliamps at most.
The device's power goes through U1, not the switch.

## Ordering from JLCPCB

1. Generate the Gerbers, drill file, BOM and positions with the JLCPCB Fabrication Toolkit in KiCad.
2. In JLCPCB's placement preview, check the rotation and position of:
   - U1 (the pin-1 dot);
   - J1 and J2 (the openings face the board edges);
   - D1 and D2 (the cathode marks).
3. Leave SW1 out of the assembly. It isn't in the BOM, so JLCPCB will skip it.

## Files

| File | What it is |
|---|---|
| `usb_c_switch.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | the KiCad 7 project |
| `usb_c_switch.pdf` | the schematic |
| `bom_jlcpcb.csv` | JLCPCB assembly BOM (SW1 not included) |
| `USB_switch.kicad_sym`, `USB_switch.pretty/` | the TPS2553 and 4PDT switch symbols, and the EG4208A footprint |
| `tools/` | the scripts that generate everything (below) |

## Rebuilding from the scripts

Everything here is generated, so a change is made in a script and the board
is rebuilt. The scripts need KiCad 7's Python module (`pcbnew`), plus numpy,
scipy and matplotlib.

Run these from the repository root. Stop at any step that exits nonzero.

```
python3 tools/make_schematic.py        # usb_c_switch.kicad_sch
python3 tools/make_pcb.py              # placed, unrouted board
python3 tools/usb_escape.py            # hand-placed routing at the USB-C pads
python3 tools/gridroute.py             # routes the rest, adds ground vias
python3 tools/finish.py                # trims dead ends, refills pours, prints the DRC summary
python3 tools/check_board.py           # every pad's net matches the schematic
kicad-cli sch export netlist --format kicadsexpr -o /tmp/net usb_c_switch.kicad_sch
python3 tools/check_netlist.py /tmp/net
python3 tools/make_bom.py              # bom_jlcpcb.csv
kicad-cli sch export pdf -o usb_c_switch.pdf usb_c_switch.kicad_sch
```

`gridroute.py` takes a few minutes. It writes the board only when every
connection is routed. Otherwise it saves `usb_c_switch-incomplete.kicad_pcb`
and exits 1.

## Checks on the current design

- **DRC:** no errors or warnings. The command-line DRC does report KiCad's standard footprint libraries as missing, which is just how it's set up here.
- **Board against schematic:** `check_board.py` and `check_netlist.py` both pass. There are 16 nets and no single-pin nets.
- **Clearances:** 0.2 mm copper to copper, 0.5 mm copper to the board edge.
- **Tracks:** 0.8 mm for 5 V wherever there's room. Vias are 0.6 mm with 0.3 mm holes.
