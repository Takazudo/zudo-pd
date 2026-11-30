"""Write operator-plan.json (the plan as an operator draws it) and plan.json (the same as single tracks and vias for apply_plan.py).
usage: build_plan.py GEOM.json OUTDIR      GEOM is dump_geometry.py output of the package board.
The plan is the DS-263 search result (trunk2.py, hops2.py, tidy.py; see search/) put on the 0.1 mm grid, with the In2.Cu section
ended on the far via of group G1 so that its round end stays clear of M12_DG. It is re-checked by the pinned DRC after this step."""
import json, math, sys
G = json.load(open(sys.argv[1])); out = sys.argv[2]
S = [  # trunk sections from J6 pad 2
 {'id': 'S1', 'layer': 'In2.Cu', 'width_mm': 4.2, 'points': [[96.54, -4.0], [96.5, -4.4], [93.5, -7.4], [76.4, -7.4], [70.8, -1.8], [51.7, -1.8]]},
 {'id': 'S2', 'layer': 'B.Cu', 'width_mm': 1.5, 'points': [[50.8, -1.8], [44.7, -1.8], [42.1, 0.8], [42.1, 8.0], [40.7, 9.4], [40.7, 14.3], [40.4, 14.6], [40.4, 15.9], [40.8, 16.3], [40.8, 19.3], [43.2, 21.7], [43.2, 26.3], [42.4, 27.1], [42.4, 29.9], [41.7, 30.6], [41.6, 30.6]]},
 {'id': 'S3', 'layer': 'F.Cu', 'width_mm': 1.5, 'points': [[41.6, 30.6], [40.5, 31.7], [40.5, 35.8], [42.5, 37.8], [42.5, 38.5]]},
 {'id': 'S4', 'layer': 'B.Cu', 'width_mm': 1.5, 'points': [[42.5, 38.5], [48.4, 44.4], [49.8, 44.4], [50.8, 43.4], [55.6, 43.4], [59.4, 47.2], [59.4, 48.0]]}]
VG = [  # node = the via that the sections meet at; stubs = 1.5 mm tracks from the node to the other three vias
 {'id': 'G1', 'between': ['S1', 'S2'], 'node': [50.8, -1.8], 'vias': [[50.8, -1.8], [51.7, -1.8], [50.8, -2.7], [51.7, -2.7]], 'stub_layers': ['B.Cu'],
  'note': 'On In2.Cu the 4.2 mm track itself covers all four vias; no In2.Cu stubs.'},
 {'id': 'G2', 'between': ['S2', 'S3'], 'node': [41.6, 30.6], 'vias': [[41.6, 30.6], [40.7, 30.6], [41.6, 31.5], [40.7, 31.5]], 'stub_layers': ['B.Cu', 'F.Cu']},
 {'id': 'G3', 'between': ['S3', 'S4'], 'node': [42.5, 38.5], 'vias': [[42.5, 38.5], [43.4, 38.5], [42.5, 39.4], [43.4, 39.4]], 'stub_layers': ['F.Cu', 'B.Cu'],
  'note': 'DS-267: one try to move the group 2.0 mm or more from the C_SW pad of L5 found no position (tooling/g3_scan.py, paper-check/g3-scan.json); the group stays. Its openings are 2.13, 2.26, 1.23 and 1.42 mm from the pad.'}]
F, B, I = 'F.Cu', 'B.Cu', 'In2.Cu'
N = [  # a path is a list of [x, y, layer of the piece that arrives at this point]; a layer change is at a via
 {'net': 'EN_N', 'width_mm': 0.2,
  'delete_segments': [{'l': F, 'a': [36.7, 33.6], 'b': [41.0, 29.3]}, {'l': F, 'a': [41.0, 29.3], 'b': [41.0, 29.2]}, {'l': B, 'a': [41.0, 29.2], 'b': [45.1, 29.1]}, {'l': B, 'a': [45.1, 29.1], 'b': [45.5, 28.7]}, {'l': B, 'a': [45.5, 28.7], 'b': [45.5, 28.5]}, {'l': B, 'a': [45.5, 28.5], 'b': [45.8, 28.2]}],
  'delete_vias': [[41.0, 29.2]], 'new_vias': [[40.4, 26.4], [41.7, 25.3], [44.6, 27.0]],
  'paths': [[[36.7, 33.6, F], [39.6, 30.7, F], [39.6, 30.1, F], [40.4, 29.3, F], [40.4, 26.4, F], [41.5, 25.3, B], [41.7, 25.3, B], [43.4, 27.0, I], [44.6, 27.0, I], [45.8, 28.2, B]]],
  'starts_at': 'the EN_N via at (36.7, 33.6)', 'ends_at': 'the end of the B.Cu track (45.8, 28.2) - (49.7, 28.1)'},
 {'net': 'FAULT_N', 'width_mm': 0.2,
  'delete_segments': [{'l': B, 'a': [44.7, 28.2], 'b': [38.2, 27.8]}, {'l': B, 'a': [38.2, 27.8], 'b': [38.0, 27.6]}, {'l': B, 'a': [38.0, 27.6], 'b': [37.8, 27.5]}, {'l': B, 'a': [37.8, 27.5], 'b': [33.1, 27.5]}],
  'delete_vias': [[44.7, 28.2]], 'new_vias': [[39.0, 22.5]],
  'paths': [[[33.1, 27.5, B], [36.1, 27.5, B], [36.1, 22.6, B], [36.2, 22.5, B], [39.0, 22.5, B], [41.1, 24.6, I], [43.3, 24.6, I], [45.3, 26.6, I], [45.3, 27.6, I], [44.7, 28.2, I]]],
  'starts_at': 'the end of the B.Cu track (33.1, 27.5) - (31.6, 29.0)', 'ends_at': 'the end of the In2.Cu track (46.8, 28.2) - (44.7, 28.2)'},
 {'net': 'PDOK', 'width_mm': 0.2,
  'delete_segments': [{'l': B, 'a': [48.6, 14.8], 'b': [37.8, 25.6]}], 'delete_vias': [], 'new_vias': [[44.6, 24.4], [41.3, 22.1]],
  'paths': [[[48.6, 14.8, B], [44.0, 19.4, B], [45.3, 20.7, B], [45.3, 23.7, B], [44.6, 24.4, B], [43.8, 24.4, I], [41.5, 22.1, I], [41.3, 22.1, I], [37.8, 25.6, B]]],
  'starts_at': 'the end of the B.Cu track (50.0, 14.8) - (48.6, 14.8)', 'ends_at': 'J5 pad 4: the last point (37.8, 25.6) lies on the pad. If the cursor snaps to the pad centre (37.2, 26.17) instead, accept that'},
 {'net': 'P5_SUP', 'width_mm': 0.2,
  'delete_segments': [{'l': B, 'a': [46.3, 30.1], 'b': [37.6, 30.0]}], 'delete_vias': [], 'new_vias': [[47.4, 25.0], [42.2, 18.7], [38.5, 16.5], [38.5, 19.9], [38.7, 30.0]],
  'paths': [[[46.3, 30.1, F], [47.4, 29.0, F], [47.4, 25.0, F], [43.9, 21.5, I], [43.9, 20.4, I], [42.2, 18.7, I], [41.7, 18.7, F], [39.5, 16.5, F], [38.5, 16.5, F], [38.5, 19.9, B], [38.5, 21.9, F], [38.3, 22.1, F], [38.3, 25.3, F], [39.6, 26.6, F], [39.6, 29.1, F], [38.7, 30.0, F], [37.6, 30.0, B]]],
  'starts_at': 'the P5_SUP via at (46.3, 30.1)', 'ends_at': 'the end of the B.Cu track (37.6, 30.0) - (30.4, 30.0)'}]
# DS-267: the old 1.0 mm B.Cu trunk branch from the Q6 via group to the via group at (51.6, 39.6) closed a loop in parallel with S4. It is removed.
# The F.Cu trunk west of G3 (the J10 / J11 feed) and its piece from G3 to (51.6, 39.6) (now a stub to the discharge cell) stay.
OLD = {'net': 'M12_OUT', 'width_mm': 1.0, 'delete_vias': [], 'new_vias': [], 'paths': [],
       'delete_segments': [{'l': B, 'a': [58.2, 48.0], 'b': [58.1, 46.2]}, {'l': B, 'a': [58.1, 46.2], 'b': [58.0, 46.0]}, {'l': B, 'a': [58.0, 46.0], 'b': [51.6, 39.6]}],
       'starts_at': '-', 'ends_at': '-', 'note': 'old parallel branch removed (DS-267); nothing is drawn for it'}
N.append(OLD)
K = lambda q: (round(q[0], 3), round(q[1], 3))
have_via = {(v['n'], K(v['at'])) for v in G['vias']}; trk = {(t['n'], t['l'], frozenset((K(t['a']), K(t['b'])))): t for t in G['tracks']}
netlen = lambda n: sum(math.dist(t['a'], t['b']) for t in G['tracks'] if t['n'] == n)
plan = {'trunk': [], 'nets': []}
for s in S:
    s['length_mm'] = round(sum(math.dist(a, b) for a, b in zip(s['points'], s['points'][1:])), 2)
    plan['trunk'] += [{'k': 't', 'l': s['layer'], 'w': s['width_mm'], 'a': a, 'b': b} for a, b in zip(s['points'], s['points'][1:])]
for g in VG:
    plan['trunk'].append({'k': 'vg', 'at': g['node'], 'vias': g['vias']})
    plan['trunk'] += [{'k': 't', 'l': l, 'w': 1.5, 'a': g['node'], 'b': v, 'pad': True} for l in g['stub_layers'] for v in g['vias'] if v != g['node']]
for n in N:
    w = n['width_mm']; gone = 0.0; draw = []
    for d in n['delete_segments']:
        t = trk[(n['net'], d['l'], frozenset((K(d['a']), K(d['b']))))]; assert abs(t['w'] - w) < 1e-9, d; d['w'] = w; gone += math.dist(d['a'], d['b'])
    for v in n['delete_vias']: assert (n['net'], K(v)) in have_via, v
    for p in n['paths']:
        for a, b in zip(p, p[1:]):
            dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1]); assert min(dx, dy) < 1e-9 or abs(dx - dy) < 1e-9, (n['net'], a, b)   # 0 / 45 / 90 degrees only
            draw.append({'l': b[2], 'w': w, 'a': a[:2], 'b': b[:2]})
        for a, b in zip(p[1:], p[2:]):   # a layer change needs a via: a new one, or one that exists and stays
            if a[2] != b[2]: assert a[:2] in n['new_vias'] or ((n['net'], K(a)) in have_via and a[:2] not in n['delete_vias']), (n['net'], a)
    added = sum(math.dist(d['a'], d['b']) for d in draw)
    n['track_length_before_mm'] = round(netlen(n['net']), 2); n['track_length_after_mm'] = round(netlen(n['net']) - gone + added, 2); n['added_mm'] = round(added - gone, 2)
    n['via_count_change'] = len(n['new_vias']) - len(n['delete_vias'])
    plan['nets'].append({'net': n['net'], 'delete': n['delete_segments'], 'delete_vias': n['delete_vias'], 'draw': draw, 'new_vias': n['new_vias']})
stub = sum(math.dist(g['node'], v) for g in VG for l in g['stub_layers'] for v in g['vias'] if v != g['node'])
m = {'net': 'M12_OUT', 'track_length_before_mm': round(netlen('M12_OUT'), 2), 'sections_mm': round(sum(s['length_mm'] for s in S), 2), 'stubs_mm': round(stub, 2)}
m['old_branch_removed_mm'] = round(sum(math.dist(d['a'], d['b']) for d in OLD['delete_segments']), 2)
m['track_length_after_mm'] = round(m['track_length_before_mm'] + m['sections_mm'] + m['stubs_mm'] - m['old_branch_removed_mm'], 2); m['new_vias'] = 12
N.remove(OLD)
json.dump({'schema_version': 2, 'units': 'mm, KiCad board coordinates (X right, Y down)', 'via': '0.8 / 0.3 mm, through', 'trunk': {'net': 'M12_OUT', 'sections': S, 'via_groups': VG, 'totals': m, 'old_branch_removed': OLD}, 'nets': N}, open(out + '/operator-plan.json', 'w'), indent=1)
json.dump(plan, open(out + '/plan.json', 'w'), indent=1)
print(m); [print(n['net'], n['track_length_before_mm'], n['track_length_after_mm'], n['added_mm'], n['via_count_change']) for n in N]
