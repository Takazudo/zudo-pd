# /// script
# dependencies = ["shapely==2.1.2"]
# ///
"""One bounded try (DS-267): positions for the three other vias of group G3 with every In1.Cu opening 2.0 mm or more from the C_SW pad of L5.
usage: g3_scan.py GEOM.json plan.json OUT.json
The node via stays at (42.5, 38.5) (opening 2.13 mm from the pad). A spot on the 0.1 mm grid within 1.3 mm of the node is free when a 0.8 mm
via there keeps 0.20 mm to all copper of other nets on F.Cu, In2.Cu and B.Cu (plan applied), its 1.5 mm stub from the node keeps 0.20 mm on
F.Cu and B.Cu, and its 0.6 mm opening disc is 2.0 mm or more from the pad."""
import itertools, json, math, sys
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
G = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2])); NET = 'M12_OUT'; NODE = (42.5, 38.5); LAY = ('F.Cu', 'In2.Cu', 'B.Cu')
gone = {(n['net'], d['l'], tuple(d['a']), tuple(d['b'])) for n in P['nets'] for d in n['delete']}; gonev = {(n['net'], tuple(v)) for n in P['nets'] for v in n.get('delete_vias', [])}
near = lambda q: math.dist(q, NODE) < 8
sh = {l: [] for l in LAY}
for t in G['tracks']:
    if t['n'] != NET and t['l'] in sh and (t['n'], t['l'], tuple(t['a']), tuple(t['b'])) not in gone and (near(t['a']) or near(t['b']) or LineString([t['a'], t['b']]).distance(Point(NODE)) < 8): sh[t['l']].append(LineString([t['a'], t['b']]).buffer(t['w'] / 2))
for v in G['vias']:
    if v['n'] != NET and (v['n'], tuple(v['at'])) not in gonev and near(v['at']):
        for l in LAY: sh[l].append(Point(v['at']).buffer(v['d'] / 2))
for p in G['pads']:
    if p['n'] != NET and near(p['at']):
        for l in LAY:
            if l in p['layers']: sh[l].append(box(*p['bb']))
for n in P['nets']:
    if n['net'] == NET: continue
    for d in n['draw']: sh[d['l']].append(LineString([d['a'], d['b']]).buffer(d['w'] / 2))
    for v in n['new_vias']:
        for l in LAY: sh[l].append(Point(v).buffer(0.4))
U = {l: unary_union(sh[l]) for l in LAY}
pad = box(*[p for p in G['pads'] if p['ref'] == 'L5' and p['pad'] == '1'][0]['bb'])
spots = []
for i in range(-13, 14):
    for j in range(-13, 14):
        q = (round(NODE[0] + 0.1 * i, 1), round(NODE[1] + 0.1 * j, 1)); d = math.dist(q, NODE)
        if d < 0.9 - 1e-9 or d > 1.3 + 1e-9: continue
        if Point(q).distance(pad) - 0.6 < 2.0: continue
        if any(Point(q).buffer(0.4).distance(U[l]) < 0.2 - 1e-9 for l in LAY): continue
        if any(LineString([NODE, q]).buffer(0.75).distance(U[l]) < 0.2 - 1e-9 for l in ('F.Cu', 'B.Cu')): continue
        spots.append(q)
sets = [s for s in itertools.combinations(spots, 3) if all(math.dist(a, b) >= 0.9 - 1e-9 for a, b in itertools.combinations(s, 2))]
# second part of the same try: the whole group moved back along S3, with the rest of S3 then drawn on B.Cu instead of F.Cu
S3 = [[41.6, 30.6], [40.5, 31.7], [40.5, 35.8], [42.5, 37.8], [42.5, 38.5]]; alt = []; tested = 0
pts = []
for a_, b_ in zip(S3, S3[1:]):
    n_ = int(round(max(abs(a_[0] - b_[0]), abs(a_[1] - b_[1])) / 0.1))
    for k in range(n_): pts.append(((round(a_[0] + (b_[0] - a_[0]) * k / n_, 1), round(a_[1] + (b_[1] - a_[1]) * k / n_, 1)), S3.index(b_)))
for nd, nxt in pts[12:]:                       # leave 1.2 mm or more of S3 after G2
    tested += 1; rest = [nd] + [tuple(q) for q in S3[nxt:]]
    if LineString(rest).buffer(0.75).distance(U['B.Cu']) < 0.2 - 1e-9: continue
    for sx in (0.9, -0.9):
        for sy in (0.9, -0.9):
            vs = [nd, (round(nd[0] + sx, 1), nd[1]), (nd[0], round(nd[1] + sy, 1)), (round(nd[0] + sx, 1), round(nd[1] + sy, 1))]
            if all(Point(v).distance(pad) - 0.6 >= 2.0 and all(Point(v).buffer(0.4).distance(U[l]) >= 0.2 - 1e-9 for l in LAY) for v in vs) and \
               all(LineString([nd, v]).buffer(0.75).distance(U[l]) >= 0.2 - 1e-9 for v in vs[1:] for l in ('F.Cu', 'B.Cu')): alt.append({'node': nd, 'vias': vs})
res = {'node': NODE, 'node_opening_to_L5_C_SW_pad_mm': round(Point(NODE).distance(pad) - 0.6, 2), 'free_spots': spots, 'sets_of_three_at_0p9_pitch': len(sets), 'first_set': sets[0] if sets else None,
       'whole_group_moved_back_along_S3': {'nodes_tested': tested, 'groups_found': len(alt), 'first': alt[0] if alt else None},
       'present_group': [[42.5, 38.5], [43.4, 38.5], [42.5, 39.4], [43.4, 39.4]], 'present_openings_to_pad_mm': [round(Point(v).distance(pad) - 0.6, 2) for v in ([42.5, 38.5], [43.4, 38.5], [42.5, 39.4], [43.4, 39.4])]}
json.dump(res, open(sys.argv[3], 'w'), indent=1); print(res)
