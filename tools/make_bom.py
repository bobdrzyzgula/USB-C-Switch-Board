#!/usr/bin/env python3
# JLCPCB assembly BOM (Comment, Designator, Footprint, JLCPCB Part #) from the
# schematic generator.  SW1, the through-hole slide switch, is left off: it
# is bought separately (E-Switch EG4208A) and soldered by hand.
# Written by Claude at Bob Drzyzgula's direction.  MIT license.
#
#   python3 tools/make_bom.py            -> bom_jlcpcb.csv
import os, re, csv, importlib.util, collections

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('m', os.path.join(HERE, 'make_schematic.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

COMMENT = {'Device:R': 'Resistor 0603 {v}', 'Device:C': 'Capacitor 0603 {v}', 'Device:LED': 'LED 0603 {v}'}
rows = collections.OrderedDict()
for ref, lib, val, pins, fp, props in m.sch.comps:
    if ref.startswith(('#', 'H', 'SW')): continue
    comment = COMMENT.get(lib, '{v}').format(v=val)
    key = (comment, fp.split(':')[-1], props.get('LCSC', ''))
    rows.setdefault(key, []).append(ref)
nat = lambda r: (re.match(r'[A-Z]+', r).group(), int(re.search(r'\d+', r).group()))
out = os.path.join(os.path.dirname(HERE), 'bom_jlcpcb.csv')
with open(out, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['Comment', 'Designator', 'Footprint', 'JLCPCB Part #（optional）'])
    for (comment, fp, lcsc), refs in sorted(rows.items(), key=lambda kv: nat(sorted(kv[1], key=nat)[0])):
        w.writerow([comment, ','.join(sorted(refs, key=nat)), fp, lcsc])
print('wrote', out)
