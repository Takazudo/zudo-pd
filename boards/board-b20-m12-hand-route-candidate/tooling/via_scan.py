# /// script
# dependencies = ["shapely==2.1.2"]
# ///
"""One bounded try (DS-267): is there a position for the P5_SUP via beside J5 whose In1.Cu opening stays separate from the J5 holes?
usage: via_scan.py GEOM.json plan.json OUT.json
Scans a 0.1 mm grid in the window between J5 and the trunk. A spot is free when a 0.8 mm via there keeps 0.20 mm to all copper of other
nets on F.Cu, In2.Cu and B.Cu (the plan applied, P5_SUP's own new pieces left out) and its 0.6 mm opening disc does not touch the
opening of J5 pads 1 and 2 (pad + 0.20 mm). Then the spot must be reachable: on B.Cu or In2.Cu from the via at (38.5, 16.5) and on F.Cu
to (38.3, 25.3), each as a 0.2 mm track with 0.20 mm clearance (grid flood fill, 8-connected)."""
import json, sys
from collections import deque
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from shapely.prepared import prep
G = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2])); NET = 'P5_SUP'
W = (35.5, 14.0, 42.5, 27.0); LAY = ('F.Cu', 'In2.Cu', 'B.Cu')
gone = {(n['net'], d['l'], tuple(d['a']), tuple(d['b'])) for n in P['nets'] for d in n['delete']}
gonev = {(n['net'], tuple(v)) for n in P['nets'] for v in n.get('delete_vias', [])}
sh = {l: [] for l in LAY}
def near(q): return W[0] - 3 <= q[0] <= W[2] + 3 and W[1] - 3 <= q[1] <= W[3] + 3
for t in G['tracks']:
    if t['n'] != NET and t['l'] in sh and (t['n'], t['l'], tuple(t['a']), tuple(t['b'])) not in gone and (near(t['a']) or near(t['b'])): sh[t['l']].append(LineString([t['a'], t['b']]).buffer(t['w'] / 2))
for v in G['vias']:
    if v['n'] != NET and (v['n'], tuple(v['at'])) not in gonev and near(v['at']):
        for l in LAY: sh[l].append(Point(v['at']).buffer(v['d'] / 2))
for p in G['pads']:
    if p['n'] != NET and near(p['at']):
        for l in LAY:
            if l in p['layers']: sh[l].append(box(*p['bb']))
for i in P['trunk']:
    if i['k'] == 't': sh[i['l']].append(LineString([i['a'], i['b']]).buffer(i['w'] / 2))
    else:
        for v in i['vias']:
            for l in LAY: sh[l].append(Point(v).buffer(0.4))
for n in P['nets']:
    if n['net'] == NET: continue
    for d in n['draw']: sh[d['l']].append(LineString([d['a'], d['b']]).buffer(d['w'] / 2))
    for v in n['new_vias']:
        for l in LAY: sh[l].append(Point(v).buffer(0.4))
U = {l: unary_union(sh[l]) for l in LAY}
viaobs = prep(unary_union([U[l].buffer(0.6) for l in LAY]))          # via centre must be outside: 0.4 + 0.2
trk = {l: prep(U[l].buffer(0.3)) for l in LAY}                        # 0.2 mm track centre: 0.1 + 0.2
j5 = unary_union([box(*p['bb']).buffer(0.2) for p in G['pads'] if p['ref'] == 'J5' and p['pad'] in ('1', '2')]).buffer(0.6)
j5p = prep(j5)
NX, NY = int(round((W[2] - W[0]) / 0.1)) + 1, int(round((W[3] - W[1]) / 0.1)) + 1
pt = lambda i, j: (round(W[0] + 0.1 * i, 1), round(W[1] + 0.1 * j, 1))
def flood(layer, start):
    free = [[not trk[layer].contains(Point(pt(i, j))) for j in range(NY)] for i in range(NX)]
    s = (int(round((start[0] - W[0]) / 0.1)), int(round((start[1] - W[1]) / 0.1))); seen = {s}; q = deque([s])
    while q:
        i, j = q.popleft()
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                a, b = i + di, j + dj
                if (di or dj) and 0 <= a < NX and 0 <= b < NY and (a, b) not in seen and free[a][b]: seen.add((a, b)); q.append((a, b))
    return seen
hopB, hopI, onF = flood('B.Cu', (38.5, 16.5)), flood('In2.Cu', (38.5, 16.5)), flood('F.Cu', (38.3, 25.3))
clear, sep, ok = [], [], []
for i in range(NX):
    for j in range(NY):
        q = pt(i, j)
        if viaobs.contains(Point(q)): continue
        clear.append(q)
        if j5p.intersects(Point(q)): continue
        sep.append(q)
        if (i, j) in onF and ((i, j) in hopB or (i, j) in hopI): ok.append({'at': q, 'hop_layer': 'B.Cu' if (i, j) in hopB else 'In2.Cu'})
I0, J0 = int(round((38.5 - W[0]) / 0.1)), int(round((19.9 - W[1]) / 0.1))
sanity = {'present_via_clear': [38.5, 19.9] in [list(c) for c in clear], 'present_via_reached_on_F': (I0, J0) in onF, 'present_via_reached_on_B': (I0, J0) in hopB}
res = {'window': W, 'via_spots_clear_of_other_copper': len(clear), 'of_those_with_opening_separate_from_J5': len(sep), 'of_those_reachable_from_both_sides': len(ok), 'reachable_spots': ok[:40],
       'present_via': [38.5, 19.9], 'sanity_of_the_scan_on_the_present_via': sanity, 'separate_spots': sep, 'present_via_separate': not j5p.intersects(Point(38.5, 19.9))}
json.dump(res, open(sys.argv[3], 'w'), indent=1); print({k: v for k, v in res.items() if k not in ('reachable_spots', 'separate_spots')}); print(sep); print(ok[:40])
