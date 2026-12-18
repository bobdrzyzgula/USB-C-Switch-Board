#!/usr/bin/env python3
# Parts list for the hand-soldered board (bom.csv), from the schematic
# generator.  Written by Claude at Bob Drzyzgula's direction.  MIT license.
#
#   python3 tools/make_bom.py            -> bom.csv
import os, re, csv, importlib.util, collections

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'make_schematic.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

NOTE = {'Device:R': '1%, 1/8 W or more', 'Device:LED': 'any 0805 indicator LED, about 2 mA here'}
CAP = {'1uF': 'X5R or X7R, 10 V or more', '10uF': 'X5R or X7R, 16 V or more (keeps more of its capacitance at 5 V)', '100nF': 'X7R, 16 V or more'}
rows = collections.OrderedDict()
for ref, lib, val, pins, fp, props in m.sch.comps:
    if ref.startswith(('#', 'H')): continue
    pkg = fp.split(':')[-1]
    pkg = {'R_0805_2012Metric': '0805', 'C_0805_2012Metric': '0805', 'LED_0805_2012Metric': '0805',
           'SOT-23-6': 'SOT-23-6 (SOT26)'}.get(pkg, pkg)
    note = props.get('MPN') or (CAP.get(val) if lib == 'Device:C' else NOTE.get(lib, ''))
    rows.setdefault((val, pkg, note), []).append(ref)
nat = lambda r: (re.match(r'[A-Z]+', r).group(), int(re.search(r'\d+', r).group()))
out = os.path.join(os.path.dirname(HERE), 'bom.csv')
with open(out, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['References', 'Qty', 'Value', 'Package', 'Part / notes'])
    for (val, pkg, note), refs in sorted(rows.items(), key=lambda kv: nat(sorted(kv[1], key=nat)[0])):
        refs = sorted(refs, key=nat)
        w.writerow([' '.join(refs), len(refs), val, pkg, note])
print('wrote', out)
