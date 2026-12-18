#!/usr/bin/env python3
# Generates usb_c_switch_hs.kicad_sch, the schematic of the hand-soldered
# version of the USB-C inline connect/disconnect switch board: through-hole
# GCT USB4085 receptacles, a Diodes AP22653 power switch and 0805 parts.  Written by Claude at Bob Drzyzgula's
# direction.  MIT license.
#
# One A4 page.  Every connection is a global net label on the pin, so the
# net names here are the net names on the board.  Rerun after editing:
#     python3 tools/make_schematic.py         (from hand-solder/)
#
# How it works
#   J1 faces the computer.  5.1k Rd on each CC pin makes the board look like
#   a plain USB device, so the computer turns on 5 V and nothing more (no PD
#   is ever negotiated through this board).
#   U1 (AP22653) passes VBUS to J2 when EN is high, limits the current to
#   about 1 A (R5), soft-starts the load and blocks reverse current.
#   C3 (10 uF) is the output capacitance the AP22653 data sheet asks for in
#   USB use; the input side stays small, as a USB device's must.
#   SW1 is one 4PDT slide switch: one pole breaks D+, one breaks D-, and one
#   moves U1's EN between VBUS and GND.  The fourth pole is spare.  Every
#   signal crossing the switch is a few milliamps or less, so its 200 mA
#   contact rating is never approached.
#   J2 faces the device.  56k Rp on each CC pin to the switched VBUS
#   advertises default USB power, so the device draws no more than USB 2.0's
#   500 mA by its own rules, and sees nothing at all when the switch is off.
#   D1 (green) is lit while J2 has power; D2 (red) lights while U1 reports an
#   overcurrent or overtemperature fault.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from schgen import Schematic

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'usb_c_switch_hs.kicad_sch')
sch = Schematic('USB-C inline switch (hand-soldered)', 'usb_c_switch_hs', paper='A4',
                credit='Claude, for R. Drzyzgula.  MIT license.')
sch.sheet('USB-C inline switch (hand-soldered)', 'usb_c_switch_hs.kicad_sch')

FP = dict(
    R='Resistor_SMD:R_0805_2012Metric', C='Capacitor_SMD:C_0805_2012Metric',
    LED='LED_SMD:LED_0805_2012Metric', USBC='USB_switch:USB_C_Receptacle_GCT_USB4085_GCT_pads',
    SOT='Package_TO_SOT_SMD:SOT-23-6', SW='USB_switch:SW_E-Switch_EG4208A_4PDT_Angled',
    HOLE='MountingHole:MountingHole_3.2mm_M3',
)

def usb(ref, at, side):
    """side 'IN' (J1, toward the computer) or 'OUT' (J2, toward the device)."""
    v = 'VBUS_IN' if side == 'IN' else 'VBUS_OUT'
    d = 'HOST' if side == 'IN' else 'DEV'
    sch.add(ref, 'Connector:USB_C_Receptacle_USB2.0_14P', 'GCT USB4085-GF-A', at,
            {'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND', 'S1': 'GND',
             'A4': v, 'A9': v, 'B4': v, 'B9': v,
             'A5': f'CC1_{side}', 'B5': f'CC2_{side}',
             'A6': f'DP_{d}', 'B6': f'DP_{d}', 'A7': f'DM_{d}', 'B7': f'DM_{d}'},
            footprint=FP['USBC'], props={'MPN': 'GCT USB4085-GF-A'})

def r(ref, val, at, a, b):
    sch.add(ref, 'Device:R', val, at, {'1': a, '2': b}, footprint=FP['R'])

def c(ref, val, at, a, b):
    sch.add(ref, 'Device:C', val, at, {'1': a, '2': b}, footprint=FP['C'])

# ---------------------------------------------------------------- toward the computer
usb('J1', (30.48, 101.6), 'IN')
sch.text('J1: to the computer', (17.78, 78.74), size=1.8)
r('R1', '5.1k', (68.58, 132.08), 'CC1_IN', 'GND')
r('R2', '5.1k', (78.74, 132.08), 'CC2_IN', 'GND')
sch.text('Rd: the computer sees a USB device\nand supplies 5 V only', (60.96, 152.4), size=1.27)
c('C1', '1uF', (91.44, 132.08), 'VBUS_IN', 'GND')
c('C2', '100nF', (101.6, 132.08), 'VBUS_IN', 'GND')
sch.add('#FLG01', 'power:PWR_FLAG', 'PWR_FLAG', (63.5, 172.72), {'1': 'VBUS_IN'})
sch.add('#FLG02', 'power:PWR_FLAG', 'PWR_FLAG', (78.74, 172.72), {'1': 'GND'})

# ---------------------------------------------------------------- power switch
sch.add('U1', 'USB_switch:AP22653W6', 'AP22653W6-7', (148.59, 69.85),
        {'1': 'VBUS_IN', '2': 'GND', '3': 'EN', '4': 'FAULT', '5': 'ILIM', '6': 'VBUS_OUT'},
        footprint=FP['SOT'], props={'MPN': 'Diodes AP22653W6-7'})
r('R5', '24.9k 1%', (125.73, 92.71), 'ILIM', 'GND')
sch.text('R5 sets the current limit:\n24.9k = 0.91 / 1.02 / 1.13 A min/typ/max\n(AP22653 data sheet best-fit equations)', (111.76, 116.84), size=1.27)
r('R6', '100k', (135.89, 92.71), 'EN', 'GND')
c('C3', '10uF', (176.53, 92.71), 'VBUS_OUT', 'GND')
c('C4', '100nF', (186.69, 92.71), 'VBUS_OUT', 'GND')
# indicators
r('R7', '1k', (199.39, 44.45), 'VBUS_OUT', 'LED_ON')
sch.add('D1', 'Device:LED', 'green ON', (199.39, 76.2), {'1': 'GND', '2': 'LED_ON'},
        footprint=FP['LED'], rot=90)
r('R8', '1k', (213.36, 44.45), 'VBUS_IN', 'LED_FLT')
sch.add('D2', 'Device:LED', 'red FAULT', (213.36, 76.2), {'1': 'FAULT', '2': 'LED_FLT'},
        footprint=FP['LED'], rot=90)

# ---------------------------------------------------------------- the switch
sch.add('SW1', 'USB_switch:SW_4PDT', 'EG4208A', (148.59, 142.24),
        {'2': 'DP_HOST', '3': 'DP_DEV', '1': None,
         '8': 'DM_HOST', '9': 'DM_DEV', '7': None,
         '11': 'EN', '12': 'VBUS_IN', '10': 'GND',
         '5': None, '4': None, '6': None,
         '13': 'GND'},
        footprint=FP['SW'], props={'MPN': 'E-Switch EG4208A'})
sch.text('SW1, all four poles move together.\n'
         'ON:  2-3 D+ through, 8-9 D- through, 11-12 EN to VBUS_IN\n'
         'OFF: 2-1 D+ open,   8-7 D- open,   11-10 EN to GND\n'
         'Pole 4-5-6 is spare.  Pin 13 is the metal bracket.', (111.76, 195.58), size=1.27)

# ---------------------------------------------------------------- toward the device
usb('J2', (232.41, 101.6), 'OUT')
sch.text('J2: to the device', (219.71, 78.74), size=1.8)
r('R3', '56k', (269.24, 132.08), 'VBUS_OUT', 'CC1_OUT')
r('R4', '56k', (279.4, 132.08), 'VBUS_OUT', 'CC2_OUT')
sch.text('Rp: default USB power', (261.62, 152.4), size=1.27)

for k, (x, y) in enumerate([(30.48, 165.1), (40.64, 165.1)]):
    sch.add(f'H{k + 1}', 'Mechanical:MountingHole', 'M3', (x, y), {}, footprint=FP['HOLE'])

sch.text('USB 2.0 only.  5 V only.  About 1 A.', (17.78, 190.5), size=1.8)

if __name__ == '__main__':
    sch.write_flat(OUT)
    print('wrote', OUT)
