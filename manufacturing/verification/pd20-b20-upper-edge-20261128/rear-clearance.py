#!/usr/bin/env python3
"""Record the B20 rear (B.Cu side) clearance envelope for the PD20 cooling follow-up (#336). Input only, no design.

Reads a tooling/dump.py dump of the saved PCB. Lists the outline, every drilled feature that reaches the rear
(through-hole pads and mounting holes, grouped per footprint with their pad-copper extents) and confirms that no
fitted SMT part sits on the rear. Via positions are summarized by count and bounding box (tented vias are not
mechanical obstacles but are electrical copper on the rear). Lead protrusion height below the rear surface is not
established: it depends on lead length, trimming and solder fillets, none of which is recorded here.

usage: rear-clearance.py dump.json mechanical.json output.json
"""
import json
import sys

g, m = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
x0, y0, x1, y1 = m['outline_bounds_mm']
groups = {}
for f in g['fps']:
    th = [p for p in f['pads'] if p.get('drill')]
    if not th:
        continue
    bx = [min(p['bbox'][0] for p in th), min(p['bbox'][1] for p in th), max(p['bbox'][2] for p in th), max(p['bbox'][3] for p in th)]
    groups[f['ref']] = {'footprint': f['fp'], 'drilled_pads': len(th), 'pad_copper_extent_mm': [round(v, 3) for v in bx],
                        'max_drill_mm': max(p['drill'] if isinstance(p['drill'], (int, float)) else max(p['drill']) for p in th)}
rear_smt = sorted(f['ref'] for f in g['fps'] if f['side'] != 'F')
vias = g['vias']
out = {'record': 'B20 rear clearance envelope (CAD input for #336; not a cooling design, not a physical fit)',
       'outline_bounds_mm': [x0, y0, x1, y1], 'size_mm': m['size_mm'],
       'coordinate_note': 'KiCad board coordinates, y down; viewed from the front. The rear faces up when installed.',
       'rear_side_footprints': rear_smt,
       'drilled_features_reaching_rear': groups,
       'vias': {'count': len(vias), 'bounding_box_mm': [min(v['c'][0] for v in vias), min(v['c'][1] for v in vias),
                                                       max(v['c'][0] for v in vias), max(v['c'][1] for v in vias)]},
       'rear_copper': 'B.Cu routing and GND pours remain on the rear; solder mask covers them (no exposed rear pads except drilled lands).',
       'not_established': ['through-hole lead protrusion height and fillet shape below the rear',
                           'any cooling plate, pad, hole pattern or fastener stack (out of scope for #337)',
                           'installed thermal margin and physical stack fit']}
json.dump(out, open(sys.argv[3], 'w'), indent=1)
open(sys.argv[3], 'a').write('\n')
print(len(groups), 'drilled footprints;', 'rear footprints:', rear_smt)
for r, v in sorted(groups.items()):
    print(r, v['footprint'], v['drilled_pads'], v['pad_copper_extent_mm'])
