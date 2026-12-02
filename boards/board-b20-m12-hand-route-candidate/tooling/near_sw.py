# /// script
# dependencies = ["shapely==2.1.2"]
# ///
"""Nearest distance of each net's new copper to switch-node copper and inductor pads. usage: near_sw.py GEOM.json plan.json OUT.json
Switch nets A_SW, B_SW, C_SW, SUP_SW; inductors L1..L7. Tracks, vias and pads only (zones are not in GEOM). Same-layer distance is edge to edge;
plan distance ignores the layer."""
import json, sys
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
G = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2])); SW = {'A_SW', 'B_SW', 'C_SW', 'SUP_SW'}
def on(l, layers): return l in layers
obs = {}  # layer -> shapes
def add(l, s, tag): obs.setdefault(l, []).append((s, tag))
for t in G['tracks']:
    if t['n'] in SW: add(t['l'], LineString([t['a'], t['b']]).buffer(t['w'] / 2), t['n'])
for v in G['vias']:
    if v['n'] in SW:
        for l in ('F.Cu', 'In2.Cu', 'B.Cu'): add(l, Point(v['at']).buffer(v['d'] / 2), v['n'])
for p in G['pads']:
    if p['n'] in SW or (p['ref'].startswith('L') and p['ref'][1:].isdigit()):
        for l in ('F.Cu', 'In2.Cu', 'B.Cu'):
            if l in p['layers']: add(l, box(*p['bb']), p['ref'] + '.' + p['pad'] + ' ' + p['n'])
items = {}
for i in P['trunk']:
    if i['k'] == 't': items.setdefault('M12_OUT', []).append((i['l'], LineString([i['a'], i['b']]).buffer(i['w'] / 2)))
    else:
        for v in i['vias']:
            for l in ('F.Cu', 'In2.Cu', 'B.Cu'): items.setdefault('M12_OUT', []).append((l, Point(v).buffer(0.4)))
for n in P['nets']:
    for d in n['draw']: items.setdefault(n['net'], []).append((d['l'], LineString([d['a'], d['b']]).buffer(d['w'] / 2)))
    for v in n['new_vias']:
        for l in ('F.Cu', 'In2.Cu', 'B.Cu'): items.setdefault(n['net'], []).append((l, Point(v).buffer(0.4)))
res = {}
for net, its in items.items():
    best = (9e9, None, None); plan = (9e9, None)
    for l, s in its:
        for ol, lst in obs.items():
            for o, tag in lst:
                d = s.distance(o)
                if ol == l and d < best[0]: best = (d, tag, l)
                if d < plan[0]: plan = (d, tag)
    res[net] = {'same_layer_mm': round(best[0], 2), 'same_layer_nearest': best[1], 'layer': best[2], 'in_plan_any_layer_mm': round(plan[0], 2), 'in_plan_nearest': plan[1]}
rows = {}   # trunk tracks against every inductor pad, in plan (layer ignored), under 3.0 mm
for i in P['trunk']:
    if i['k'] != 't' or i.get('pad'): continue
    s_ = LineString([i['a'], i['b']]).buffer(i['w'] / 2)
    for p in G['pads']:
        if p['ref'].startswith('L') and p['ref'][1:].isdigit():
            d = round(s_.distance(box(*p['bb'])), 2); k = (i['l'], p['ref'] + '.' + p['pad'] + ' ' + p['n'])
            if d < 3.0 and d < rows.get(k, 9e9): rows[k] = d
res['trunk_sections_to_inductor_pads_in_plan_under_3mm'] = [{'trunk_layer': k[0], 'pad': k[1], 'pad_layer': 'F.Cu', 'mm': d} for k, d in sorted(rows.items(), key=lambda kv: kv[1])]
json.dump(res, open(sys.argv[3], 'w'), indent=1); [print(k, v) for k, v in res.items()]
