# USB-C Switch Board: hand-soldered version

This board does the same job as the one in the repository root, with parts
chosen to be soldered by hand and bought from DigiKey:

- **J1, J2:** GCT USB4085-GF-A, a USB-C receptacle whose pins all go through the board.
- **U1:** Diodes AP22653W6-7, in place of the TI TPS2553. The pinout is the same.
- **Resistors, capacitors and LEDs:** 0805.

The board is 52 × 30 mm and two layers. JLCPCB (or anyone) makes the bare
board; you populate it.

Status: designed; not yet built or tested.

Written by Claude at R. Drzyzgula's direction. MIT license.

How the board works, which side goes to the computer, and the safety notes
are the same as for the main board: see the [main README](../README.md). The
differences are below.

## What changed from the main board

- **U1 is a Diodes AP22653W6-7.**
  - It's active-high, and it limits current rather than latching off: it holds the output at the limit, and shuts down only if it overheats.
  - R5 is 24.9k. The data sheet's equations give 0.91 A minimum, 1.02 A typical and 1.13 A maximum.
  - Its absolute maximum on any pin is 6.0 V, lower than the TPS2553's 7 V. That makes the main README's warning about "fast chargers" on the PC side matter even more.
  - The data sheet asks for at least 10 µF on the output in USB use. C3 is 10 µF, with C4 (100 nF) beside it. The input side keeps 1 µF plus 100 nF, because a USB device may present no more than 10 µF to the computer.
- **J1 and J2 are through-hole USB4085s.**
  - The footprint is KiCad's, with the signal pads changed to the 0.65 mm diameter in GCT's recommended layout (drawing rev B, sheet 2). That leaves 0.20 mm between pads.
  - The holes are 0.40 mm, as GCT specifies. That leaves a ring of copper only 0.125 mm wide around each hole, which is GCT's own figure but under the 0.18 mm minimum JLCPCB states. JLCPCB's design check may flag it. If they decline to make the boards, the fix is a slightly smaller hole: the pins are 0.22 × 0.15 mm.
  - Each USB-C pin on the B row sits next to the A-row pin it pairs with, so the pairs are joined right at the connector. D+ crosses on the top layer and D− on the bottom. CC2 has no partner pin: it leaves on the bottom layer under the connector, between the shell legs.
- **0805 passives.** Their reference designators stay on the silkscreen as an assembly guide. The exceptions are the capacitors, where there's no room, and the LEDs and switch, which are labeled already.

## Parts

`bom.csv` lists every part. Here are the ones with a specific part number:

| Ref | Part |
|---|---|
| J1, J2 | GCT USB4085-GF-A |
| U1 | Diodes AP22653W6-7 (SOT26, active-high enable, current limiting) |
| SW1 | E-Switch EG4208A |

The rest are ordinary 0805 parts:

| Ref | Value |
|---|---|
| R1, R2 | 5.1k |
| R3, R4 | 56k |
| R5 | 24.9k, 1% |
| R6 | 100k |
| R7, R8 | 1k |
| C1 | 1 µF |
| C2, C4 | 100 nF |
| C3 | 10 µF, X5R or X7R. Use a 16 V or higher rating: it keeps more of its capacitance at 5 V. |
| D1 | green LED |
| D2 | red LED |

## Assembly order

1. U1 and the 0805 parts.
2. J1 and J2. Check that the shell legs sit fully in their slots before soldering the pins.
3. SW1.
4. Before plugging in a device, connect only the PC side and check the green LED with the switch in both positions. It should light in one and not the other.

## Rebuilding from the scripts

Run these from this folder (`hand-solder/`). The steps and requirements are
the same as for the main board:

```
python3 tools/make_schematic.py
python3 tools/make_pcb.py
python3 tools/usb_escape.py
python3 tools/gridroute.py
python3 tools/finish.py
python3 tools/check_board.py
kicad-cli sch export netlist --format kicadsexpr -o /tmp/net usb_c_switch_hs.kicad_sch
python3 tools/check_netlist.py /tmp/net
python3 tools/make_bom.py
kicad-cli sch export pdf -o usb_c_switch_hs.pdf usb_c_switch_hs.kicad_sch
```

## Checks on the current design

- **DRC:** no clearance, connection or courtyard errors. Two warnings remain: switch bracket holes with a single thermal spoke. These are harmless, since the bracket holes are only mechanical. The command-line DRC also reports KiCad's standard footprint libraries as missing, which is just how it's set up here.
- **Board against schematic:** `check_board.py` and `check_netlist.py` both pass. There are 16 nets.
