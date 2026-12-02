# /// script
# dependencies = ["shapely==2.1.2"]
# ///
"""In1.Cu ground openings under the new -12 V trunk, and their distance to switch-node pads (DS-267). usage: trunk_plane_cover.py GEOM.json plan.json CAND.fill OUT.json
The trunk shape is every new M12_OUT track of the plan plus its via pads, in plan. An opening is a part of that shape with no filled In1.Cu GND
copper below it (the saved fill of the candidate board). Switch pads are the pads on A_SW, B_SW, C_SW and SUP_SW. Distances are in plan, edge to edge."""
import json, sys
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
G = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2])); F = json.load(open(sys.argv[3])); SW = {'A_SW', 'B_SW', 'C_SW', 'SUP_SW'}
plane = unary_union([Polygon(p['outline']).buffer(0) for z in F if z['layer'] == 'In1.Cu' and z['net'] == 'GND' for p in z['polys']])
shapes = []
for i in P['trunk']:
    if i['k'] == 't': shapes.append(LineString([i['a'], i['b']]).buffer(i['w'] / 2))
    else: shapes += [Point(v).buffer(0.4) for v in i['vias']]
trunk = unary_union(shapes); open_ = trunk.difference(plane.buffer(0.001))
parts = [g for g in (open_.geoms if hasattr(open_, 'geoms') else [open_]) if g.area > 0.01]
pads = [(p['ref'] + '.' + p['pad'] + ' ' + p['n'], box(*p['bb'])) for p in G['pads'] if p['n'] in SW]
rows = []
for g in parts:
    d, tag = min((g.distance(s), t) for t, s in pads)
    rows.append({'at': [round(g.centroid.x, 1), round(g.centroid.y, 1)], 'size_mm': [round(g.bounds[2] - g.bounds[0], 2), round(g.bounds[3] - g.bounds[1], 2)], 'area_mm2': round(g.area, 2),
                 'nearest_switch_pad': tag, 'distance_mm': round(d, 2), 'within_2mm': d < 2.0})
rows.sort(key=lambda r: r['distance_mm'])
res = {'trunk_area_mm2': round(trunk.area, 1), 'trunk_area_over_in1_gnd_mm2': round(trunk.intersection(plane).area, 1), 'openings_under_the_trunk': len(rows),
       'openings_within_2mm_of_a_switch_pad': [r for r in rows if r['within_2mm']], 'all_openings': rows}
json.dump(res, open(sys.argv[4], 'w'), indent=1); print({k: v for k, v in res.items() if k != 'all_openings'}); [print(r) for r in rows]
