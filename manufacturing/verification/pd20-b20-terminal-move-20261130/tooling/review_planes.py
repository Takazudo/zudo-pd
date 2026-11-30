# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["shapely==2.1.2"]
# ///
"""Layout review screen for the B20 J6 / J7 candidate: planes, switching cells and displaced nets (GEOMETRIC SCREEN, NOT A FIELD SOLVE).

usage: review_planes.py BASE.dump CAND.dump BASE.fill CAND.fill GEOM OUT.json
It compares saved filled copper of the base and the candidate and locates every new track and via against the three
switching cells. It cannot establish EMI, noise or return-current behaviour; those need a bench measurement.
"""
import hashlib, json, sys
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
base, cand, bfill, cfill, geom = (json.load(open(a)) for a in sys.argv[1:6])
r3 = lambda v: round(v, 3)
STAGES = {'A (+12 V buck)': ('U1', 'C3', 'D1', 'L1'), 'B (+5 V buck)': ('U2', 'C7', 'D2', 'L3'), 'C (-12 V inverter)': ('U3', 'CCIN1', 'D3', 'L5')}
SW_NETS = ('A_SW', 'B_SW', 'C_SW')
DISPLACED = ('M12_DG', 'P5_SUP', 'EN_E', 'P5_PRE')


def fill(doc, zone):
    polys = [Polygon(p['outline']).buffer(0) for z in doc if z['zone'] == zone for p in z['polys']]
    return unary_union(polys)


def parts(g):
    return [] if g.is_empty else list(getattr(g, 'geoms', [g]))


cells = {}
for name, refs in STAGES.items():
    hot = [box(*p['bbox']) for p in geom['pads'] if p['ref'] in refs[:3]]
    full = [box(*p['bbox']) for p in geom['pads'] if p['ref'] in refs]
    cells[name] = {'hot': unary_union(hot).convex_hull, 'cell': unary_union(full).convex_hull}
sw_copper = unary_union([box(*p['bbox']) for p in geom['pads'] if p['net'] in SW_NETS]
                        + [LineString([t[2:4], t[4:6]]).buffer(t[6] / 2) for t in cand['tracks'] if t[0] in SW_NETS])

key_t = lambda t: tuple(t[:7])
old_t = {key_t(t) for t in base['tracks']}; new_tracks = [t for t in cand['tracks'] if key_t(t) not in old_t]
old_v = {tuple(v[:5]) for v in base['vias']}; new_vias = [v for v in cand['vias'] if tuple(v[:5]) not in old_v]
out = {'schema_version': 1, 'status': 'CANDIDATE REVIEW SCREEN. Geometric only; NOT a field solve, NOT a measurement, NOT an acceptance.',
       'inputs_sha256': {a: hashlib.sha256(open(a, 'rb').read()).hexdigest() for a in sys.argv[1:6]},
       'layer_roles': {}, 'planes': {}, 'cells': {}, 'new_copper': {}, 'findings': []}

zones = [z for z in cand['zones'] if not z['rule']]
for layer in ('F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'):
    out['layer_roles'][layer] = sorted({z['net'] + ' zone ' + z['name'] for z in zones if layer in z['layers']}) or ['no zone; routing layer only']
out['in2_has_no_zone'] = out['layer_roles']['In2.Cu'] == ['no zone; routing layer only']
out['new_tracks_on_In1'] = sum(t[1] == 'In1.Cu' for t in new_tracks)

for zone in ('GND_IN1', 'GND_F', 'GND_B', 'M12_RAW_B'):
    b, c = fill(bfill, zone), fill(cfill, zone)
    lost = [g for g in parts(b.difference(c)) if g.area > 0.01]
    gained = [g for g in parts(c.difference(b)) if g.area > 0.01]
    rows = []
    for g in sorted(lost, key=lambda g: -g.area):
        x0, y0, x1, y1 = g.bounds
        mr = g.minimum_rotated_rectangle; xs = list(mr.exterior.coords)
        sides = sorted(Point(xs[i]).distance(Point(xs[i + 1])) for i in range(2))
        rows.append({'bbox_mm': [r3(x0), r3(y0), r3(x1), r3(y1)], 'area_mm2': r3(g.area), 'length_mm': r3(sides[1]), 'width_mm': r3(sides[0]),
                     'inside_cell': sorted(n for n, k in cells.items() if g.intersects(k['cell'])),
                     'under_hot_loop': sorted(n for n, k in cells.items() if g.intersects(k['hot']))})
    out['planes'][zone] = {'area_mm2': [r3(b.area), r3(c.area)], 'pieces': [len(parts(b)), len(parts(c))],
                           'interior_holes': [sum(len(g.interiors) for g in parts(b)), sum(len(g.interiors) for g in parts(c))],
                           'lost_regions': len(rows), 'lost_area_mm2': r3(sum(r['area_mm2'] for r in rows)), 'gained_area_mm2': r3(sum(g.area for g in gained)),
                           'longest_lost_region_mm': max((r['length_mm'] for r in rows), default=0),
                           'lost_under_a_hot_loop': [r for r in rows if r['under_hot_loop']], 'lost_inside_a_cell': [r for r in rows if r['inside_cell']],
                           'largest_lost_regions': rows[:12]}

in1 = fill(cfill, 'GND_IN1')
for name, k in cells.items():
    b1 = fill(bfill, 'GND_IN1')
    out['cells'][name] = {'hot_loop_hull_bbox_mm': [r3(v) for v in k['hot'].bounds], 'cell_hull_bbox_mm': [r3(v) for v in k['cell'].bounds],
                          'in1_gnd_cover_of_hot_loop': [r3(b1.intersection(k['hot']).area / k['hot'].area), r3(in1.intersection(k['hot']).area / k['hot'].area)],
                          'in1_gnd_cover_of_cell': [r3(b1.intersection(k['cell']).area / k['cell'].area), r3(in1.intersection(k['cell']).area / k['cell'].area)]}

by_net = {}
for t in new_tracks:
    line = LineString([t[2:4], t[4:6]]); body = line.buffer(t[6] / 2)
    row = by_net.setdefault(t[0], {'tracks': 0, 'length_by_layer_mm': {}, 'vias': 0, 'crosses_hot_loop': {}, 'crosses_cell': {}, 'min_gap_to_hot_loop_mm': {},
                                   'in2_length_mm': 0.0, 'in2_length_under_in1_gnd_mm': 0.0, 'in2_min_gap_to_sw_copper_plan_mm': None,
                                   'in2_length_over_m12_raw_b_pour_mm': 0.0})
    row['tracks'] += 1; row['length_by_layer_mm'][t[1]] = row['length_by_layer_mm'].get(t[1], 0) + line.length
    for name, k in cells.items():
        if body.intersects(k['hot']): row['crosses_hot_loop'].setdefault(name, {}); row['crosses_hot_loop'][name][t[1]] = row['crosses_hot_loop'][name].get(t[1], 0) + line.intersection(k['hot']).length
        if body.intersects(k['cell']): row['crosses_cell'].setdefault(name, {}); row['crosses_cell'][name][t[1]] = row['crosses_cell'][name].get(t[1], 0) + line.intersection(k['cell']).length
        d = body.distance(k['hot']); row['min_gap_to_hot_loop_mm'][name] = min(d, row['min_gap_to_hot_loop_mm'].get(name, 1e9))
    if t[1] == 'In2.Cu':
        row['in2_length_mm'] += line.length; row['in2_length_under_in1_gnd_mm'] += line.intersection(in1).length
        d = body.distance(sw_copper); row['in2_min_gap_to_sw_copper_plan_mm'] = d if row['in2_min_gap_to_sw_copper_plan_mm'] is None else min(d, row['in2_min_gap_to_sw_copper_plan_mm'])
        row['in2_length_over_m12_raw_b_pour_mm'] += line.intersection(fill(cfill, 'M12_RAW_B')).length
for v in new_vias:
    row = by_net.setdefault(v[0], {'tracks': 0, 'vias': 0}); row['vias'] = row.get('vias', 0) + 1
    hit = sorted(n for n, k in cells.items() if Point(v[1], v[2]).buffer(v[3] / 2).intersects(k['cell']))
    if hit: row.setdefault('vias_inside_cell', []).append([v[1], v[2], hit])


def rnd(o):
    if isinstance(o, float): return r3(o)
    if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, list): return [rnd(v) for v in o]
    return o


out['new_copper'] = rnd(dict(sorted(by_net.items())))
out['existing_in2_tracks_by_net_mm'] = rnd({n: sum(LineString([t[2:4], t[4:6]]).length for t in base['tracks'] if t[1] == 'In2.Cu' and t[0] == n)
                                            for n in sorted({t[0] for t in base['tracks'] if t[1] == 'In2.Cu'})})
json.dump(rnd(out), open(sys.argv[6], 'w'), indent=1)
