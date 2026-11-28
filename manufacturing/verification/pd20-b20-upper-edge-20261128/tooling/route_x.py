"""Route the moved B20 parts on the extended board. usage: route_x.py geom.json DELTA out.json"""
import sys, json, math, os
D = float(sys.argv[2]); os.environ['B20X_H'] = str(85 + D)
sys.path.insert(0, 'tmp/b20x'); import d2route as R
from shapely.geometry import Polygon, Point, box, LineString
from shapely.strtree import STRtree
g = json.load(open(sys.argv[1]))
MOVED = set(json.load(open('tmp/b20x/moved.json')))
def sh(pt, d): return [pt[0], pt[1] + d]
def shift(g, d):
    for t in g['tracks']: t['a'] = sh(t['a'], d); t['b'] = sh(t['b'], d)
    for v in g['vias']: v['c'] = sh(v['c'], d)
    for f in g['fps']:
        f['y'] += d
        f['cy'] = [sh(p, d) for p in f['cy']]
        for p in f['pads']:
            p['c'] = sh(p['c'], d); b = p['bbox']; p['bbox'] = [b[0], b[1] + d, b[2], b[3] + d]
    for z in g['zones']: z['pts'] = [sh(p, d) for p in z['pts']]
shift(g, D)
SHARED = ['M12_OUT', 'M12_DG', 'DIS_P', 'P12_OUT', 'P5_OUT', 'P5_SUP']
CU = ['F.Cu', 'In2.Cu', 'B.Cu']
# --- connected components of existing shared-net copper; drop orphans (no pad of an unmoved footprint)
orphans = {'tracks': [], 'vias': []}
JOIN = []
for net in SHARED:
    items = []
    for k, t in enumerate(g['tracks']):
        if t['net'] == net: items.append(('t', k, {t['l']}, LineString([t['a'], t['b']]).buffer(t['w'] / 2 + 1e-3) if t['a'] != t['b'] else Point(t['a']).buffer(t['w'] / 2)))
    for k, v in enumerate(g['vias']):
        if v['net'] == net: items.append(('v', k, set(CU), Point(v['c']).buffer(v['d'] / 2)))
    for f in g['fps']:
        for p in f['pads']:
            if p['net'] == net:
                lay = set(CU) if p['drill'] > 0 else {('F.Cu' if 'F' in p['layers'] else 'B.Cu')}
                items.append(('p', (f['ref'], p['num'], f['ref'] not in MOVED), lay, box(*p['bbox'])))
    par = list(range(len(items)))
    def fnd(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    tr = STRtree([i[3] for i in items])
    for a, it in enumerate(items):
        for b in tr.query(it[3]):
            if b <= a or not (it[2] & items[b][2]): continue
            if it[3].intersects(items[b][3]): par[fnd(a)] = fnd(b)
    good = {fnd(a) for a, it in enumerate(items) if it[0] == 'p' and it[1][2]}
    if len(good) > 1:
        comps = {c: [(l, it[3]) for a, it in enumerate(items) if fnd(a) == c for l in it[2]] for c in good}
        JOIN.append((net, sorted(comps.values(), key=len)))
    for a, it in enumerate(items):
        if fnd(a) not in good and it[0] != 'p':
            orphans['tracks' if it[0] == 't' else 'vias'].append(it[1])
    print(net, 'components', len({fnd(a) for a in range(len(items))}), 'kept', len(good), 'orphan items', sum(1 for a, it in enumerate(items) if fnd(a) not in good and it[0] != 'p'))
orph_out = {'tracks': [[sh(g['tracks'][k]['a'], -D), sh(g['tracks'][k]['b'], -D), g['tracks'][k]['l'], g['tracks'][k]['net']] for k in orphans['tracks']],
            'vias': [[sh(g['vias'][k]['c'], -D), g['vias'][k]['net']] for k in orphans['vias']]}
ot, ov = set(orphans['tracks']), set(orphans['vias'])
g['tracks'] = [t for k, t in enumerate(g['tracks']) if k not in ot]
g['vias'] = [v for k, v in enumerate(g['vias']) if k not in ov]
r = R.Router(g, [])
pads = {(f['ref'], p['num']): box(*p['bbox']) for f in g['fps'] for p in f['pads']}
F = 'F.Cu'
def P(ref, *nums): return [(F, pads[(ref, n)]) for n in nums]
def netcopper(net):
    out = []
    for t in g['tracks']:
        if t['net'] == net and t['l'] in CU: out.append((t['l'], LineString([t['a'], t['b']]).buffer(t['w'] / 2)))
    for v in g['vias']:
        if v['net'] == net: out += [(l, Point(v['c']).buffer(v['d'] / 2)) for l in CU]
    for f in g['fps']:
        if f['ref'] in MOVED: continue
        for p in f['pads']:
            if p['net'] == net: out += [(l, box(*p['bbox'])) for l in (CU if p['drill'] > 0 else [F])]
    return out
EX = {n: netcopper(n) for n in SHARED}
Fonly = dict(layers=[F], allow_via=False)
fails = []
def must(x, what):
    if x is None or x is False: fails.append(what)
    return x
# pulse loops on F.Cu, no vias
for net, a, b in [('P12_DX', P('RX12', '1'), P('Q51', '9', '5', '6', '7', '8')), ('P5_DX', P('RX5', '1'), P('Q52', '9', '5', '6', '7', '8')),
                  ('M12_DX', P('RXN3', '2'), P('Q55', '9', '5', '6', '7', '8')), ('M12_DXB', P('RXN3', '1'), P('RXN2', '2')),
                  ('M12_DXA', P('RXN2', '1'), P('R76', '2'))]:
    must(r.route(net, a, b, 1.5, label=net, **Fonly) or r.route(net, a, b, 1.2, label=net + ' 1.2', **Fonly), net)
for ref, net in (('Q51', 'GND'), ('Q52', 'GND'), ('Q55', 'M12_OUT'), ('Q8', 'DIS_P')):
    must(R.tree(r, net, [P(ref, '1'), P(ref, '2'), P(ref, '3')], 0.3, **Fonly), ref + ' bar')
# rails
JP = {'P12_OUT': P('J7', '2'), 'P5_OUT': P('J7', '1')}
for net, ref in (('P12_OUT', 'RX12'), ('P5_OUT', 'RX5')):
    s = r.route(net, P(ref, '2'), [(l, pads[('J7', '2' if net == 'P12_OUT' else '1')]) for l in CU], 1.5, lc=[1.0, 1.5, 1.2], label=ref + '->J7')
    if s is None: s = r.route(net, P(ref, '2'), EX[net], 1.2, lc=[1.0, 1.5, 1.2], label=ref + '->rail')
    must(s, ref + ' rail'); R.twins(r, net, s, n=2)
mo = r.route('M12_OUT', P('Q55', '1', '2', '3'), EX['M12_OUT'], 1.5, lc=[1.5, 1.0, 1.0], label='Q55->M12_OUT')
if mo is None: mo = r.route('M12_OUT', P('Q55', '1', '2', '3'), EX['M12_OUT'], 1.0, lc=[1.5, 1.0, 1.0], label='Q55->M12_OUT 1.0')
must(mo, 'M12_OUT feed'); R.twins(r, 'M12_OUT', mo, n=2)
# GND returns
for ref, num, n in (('Q51', '2', 4), ('Q52', '2', 4), ('R76', '1', 4), ('CDG12', '2', 1), ('CDG5', '2', 1), ('D5', '1', 1),
                    ('Q7', '2', 1), ('R82', '2', 1), ('CSO3', '2', 2), ('C19', '2', 1), ('C23', '2', 1)):
    R.stitch(r, 'GND', pads[(ref, num)], n=n, layer=F)
# local nets
must(R.tree(r, 'P12_DG', [P('Q51', '4'), P('RDG12', '2'), P('CDG12', '1')], 0.3), 'P12_DG')
must(R.tree(r, 'P5_DG', [P('Q52', '4'), P('RDG5', '2'), P('CDG5', '1')], 0.3), 'P5_DG')
must(R.tree(r, 'M12_OUT', [P('C44', '2'), P('C45', '2'), P('D4', '2'), P('Q9', '2'), P('Q13', '2'), P('RSQ3', '2'), P('RSQ4', '2')], 0.4, root=P('Q55', '1', '2', '3')), 'M12_OUT local')
must(R.tree(r, 'M12_DG', [P('C44', '1'), P('C45', '1'), P('D4', '1'), P('Q9', '3')], 0.3, root=P('Q55', '4')), 'M12_DG local')
must(R.tree(r, 'SEQ_G', [P('RSQ2', '2'), P('RSQ3', '1'), P('Q9', '1'), P('Q13', '3')], 0.25), 'SEQ_G')
must(R.tree(r, 'SEQ_Z', [P('D5', '2'), P('RSQ4', '1'), P('Q13', '1')], 0.25), 'SEQ_Z')
must(R.tree(r, 'SEQ_PD', [P('Q8', '9', '5', '6', '7', '8'), P('RSQ2', '1')], 0.3), 'SEQ_PD')
must(R.tree(r, 'SEQ_EN_N', [P('Q7', '3'), P('RSQ1', '2'), P('Q8', '4')], 0.25), 'SEQ_EN_N')
must(R.tree(r, 'SEQ_RG', [P('R81', '2'), P('R82', '1'), P('Q7', '1')], 0.25), 'SEQ_RG')
must(R.tree(r, 'DIS_P', [P('Q8', '1', '2', '3'), P('RSQ1', '1')], 0.25), 'DIS_P seq')
must(R.tree(r, 'DIS_P', [P('RDG12', '1'), P('RDG5', '1')], 0.25), 'DIS_P A')
# feeds to the existing nets
must(R.tree(r, 'M12_DG', [P('Q55', '4')], 0.25, root=EX['M12_DG'], lc=[4.0, 1.0, 1.2]), 'M12_DG feed')
must(R.tree(r, 'P12_OUT', [P('R81', '1')], 0.25, root=EX['P12_OUT'], lc=[4.0, 1.0, 1.2]), 'R81 feed')
must(R.tree(r, 'DIS_P', [P('RDG12', '1')], 0.25, root=EX['DIS_P'], lc=[4.0, 1.0, 1.2]), 'DIS_P A feed')
must(R.tree(r, 'DIS_P', [P('Q8', '1', '2', '3')], 0.25, root=EX['DIS_P'] + P('RDG12', '1'), lc=[4.0, 1.0, 1.2]), 'DIS_P seq feed')
for ref in ('CSO3', 'C19', 'C23'):
    must(R.tree(r, 'P5_SUP', [P(ref, '1')], 0.4 if ref == 'CSO3' else 0.25, root=EX['P5_SUP'] + (P('CSO3', '1') if ref != 'CSO3' else []), lc=[2.0, 1.0, 1.2]), ref + ' P5_SUP')
for net, comps in JOIN:
    for c in comps[:-1]:
        must(r.route(net, [(l, q) for l, q in c if l in CU], [(l, q) for l, q in comps[-1] if l in CU], 0.4, label=net + ' join'), net + ' join')
items = []
for it in r.items:
    net, kind = it[0], it[1]
    if kind == 't': items.append([net, 't', sh(it[2], -D), sh(it[3], -D), it[4], it[5]])
    else: items.append([net, 'v', sh(it[2], -D)])
json.dump({'items': items, 'orphans': orph_out, 'fails': fails}, open(sys.argv[3], 'w'))
print('items', len(items), 'fails', fails)
