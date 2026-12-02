# /// script
# dependencies = ["shapely==2.1.2"]
# ///
"""In1.Cu ground plane and a plan's new vias. usage: plane_check.py geom.json plan.json BASE.fill CHECK.fill OUT.json
The saved fill is fractured (no hole list), so openings are rebuilt: every non-GND via and through-hole pad is a disc of
its copper radius plus 0.20 mm. Clusters of touching discs that contain a new via are listed with their bounding size."""
import json, sys
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
G = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2]))
def area(f): return sum(Polygon(p['outline']).area for z in json.load(open(f)) if z['layer'] == 'In1.Cu' and z['net'] == 'GND' for p in z['polys'])
def pieces(f): return sum(len(z['polys']) for z in json.load(open(f)) if z['layer'] == 'In1.Cu' and z['net'] == 'GND')
gone = [tuple(v) for n in P['nets'] for v in n.get('delete_vias', [])]
old = [Point(v['at']).buffer(v['d'] / 2 + 0.2) for v in G['vias'] if v['n'] != 'GND' and tuple(v['at']) not in gone] + [box(*p['bb']).buffer(0.2) for p in G['pads'] if p['drill'] > 0 and p['n'] != 'GND']
newp = [v for i in P['trunk'] if i['k'] == 'vg' for v in i['vias']] + [v for n in P['nets'] for v in n['new_vias']]
new = [Point(v).buffer(0.6) for v in newp]
u = unary_union(old + new); geoms = list(u.geoms) if hasattr(u, 'geoms') else [u]
rows = []
for g in geoms:
    k = [v for v in newp if g.contains(Point(v))]
    if k: rows.append({'new_vias': len(k), 'at': [round(g.centroid.x, 1), round(g.centroid.y, 1)], 'opening_mm': [round(g.bounds[2] - g.bounds[0], 2), round(g.bounds[3] - g.bounds[1], 2)]})
rows.sort(key=lambda r: -max(r['opening_mm']))
res = {'in1_gnd_pieces': {'before': pieces(sys.argv[3]), 'after': pieces(sys.argv[4])}, 'in1_gnd_area_mm2': {'before': round(area(sys.argv[3]), 1), 'after': round(area(sys.argv[4]), 1)},
       'new_vias': len(newp), 'openings_with_new_vias': rows, 'longest_opening_mm': max(max(r['opening_mm']) for r in rows)}
json.dump(res, open(sys.argv[5], 'w'), indent=1); print({k: v for k, v in res.items() if k != 'openings_with_new_vias'}); [print(r) for r in rows[:6]]
