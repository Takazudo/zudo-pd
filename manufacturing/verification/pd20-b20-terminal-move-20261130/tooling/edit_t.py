"""B20 J6 / J7 move to the upper edge: bounded geometry edit with pinned pcbnew. usage: edit_t.py IN OUT plan.json routes.json"""
import json, os, sys
import wx; _a = wx.App(False)
import pcbnew as p
sys.path.insert(0, os.path.join(os.getcwd(), 'scripts/pcb/board-b20'))
from deterministic_ids import stable_id
b = p.LoadBoard(sys.argv[1]); plan = json.load(open(sys.argv[3])); routes = json.load(open(sys.argv[4]))
V = lambda x, y: p.VECTOR2I(p.FromMM(x), p.FromMM(y)); P2 = lambda v: (round(p.ToMM(v.x), 4), round(p.ToMM(v.y), 4))
fps = {f.GetReference(): f for f in b.GetFootprints()}
log = {'moved': {}, 'texts': [], 'added': 0}
for m in plan['moved']:
    f = fps[m['ref']]; before = {q.GetNumber(): q.GetNetname() for q in f.Pads()}
    f.SetPosition(V(m['at'][0], m['at'][1])); f.SetOrientationDegrees(m['at'][2])
    assert not f.IsFlipped()
    for q in f.Pads():
        assert P2(q.GetPosition()) == tuple(m['pads'][q.GetNumber()]), (m['ref'], q.GetNumber(), P2(q.GetPosition()))
        assert q.GetNetname() == before[q.GetNumber()]
    log['moved'][m['ref']] = {'at': m['at'], 'pads': {q.GetNumber(): [q.GetNetname(), list(P2(q.GetPosition()))] for q in f.Pads()}}
seen = {'front': set(), 'back': set()}
for d in b.GetDrawings():
    if not isinstance(d, p.PCB_TEXT): continue
    side = 'front' if d.GetLayer() == p.F_SilkS else 'back' if d.GetLayer() == p.B_SilkS else None
    if side and d.GetText() in plan['texts'][side] and d.IsMirrored() == (side == 'back'):
        x, y = plan['texts'][side][d.GetText()]; d.SetPosition(V(x, y)); d.SetTextAngleDegrees(0 if side == 'front' else 90)
        assert d.GetText() not in seen[side]; seen[side].add(d.GetText()); log['texts'].append([side, d.GetText(), x, y])
    elif side == 'front' and d.GetText() == plan['texts']['legend']['old']:
        d.SetText(plan['texts']['legend']['new']); d.SetPosition(V(*plan['texts']['legend']['at'])); log['texts'].append(['legend', d.GetText()])
assert all(len(seen[s]) == 4 for s in seen) and len(log['texts']) == 9, log['texts']
tracks = list(b.GetTracks())
near = lambda a, c: abs(a[0] - c[0]) < 0.002 and abs(a[1] - c[1]) < 0.002
for r in routes.get('ripped', []):
    hit = [t for t in tracks if t.Type() == p.PCB_TRACE_T and t.GetNetname() == r['net'] and t.GetLayerName() == r['l']
           and near(P2(t.GetStart()), r['a']) and near(P2(t.GetEnd()), r['b'])]
    assert len(hit) == 1, r; tracks.remove(hit[0]); b.Delete(hit[0]); log['removed'] = log.get('removed', 0) + 1
for c in routes.get('removed_gnd_vias', []):
    hit = [t for t in tracks if t.Type() == p.PCB_VIA_T and t.GetNetname() == 'GND' and P2(t.GetPosition()) == (round(c[0], 4), round(c[1], 4))]
    assert len(hit) == 1, c; b.Delete(hit[0])
for k, it in enumerate(routes['items']):
    n = b.FindNet(it['net']); assert n is not None
    it = {k_: v for k_, v in it.items() if k_ != 'bar'}
    if it['k'] == 't':
        t = p.PCB_TRACK(b); t.SetStart(V(*it['a'])); t.SetEnd(V(*it['b'])); t.SetWidth(p.FromMM(it['w'])); t.SetLayer(b.GetLayerID(it['l']))
    else:
        t = p.PCB_VIA(b); t.SetPosition(V(*it['c'])); t.SetWidth(p.FromMM(0.8)); t.SetDrill(p.FromMM(0.3)); t.SetLayerPair(p.F_Cu, p.B_Cu)
    t.SetNet(n); stable_id(t, 'b20-terminal-move', k, json.dumps(it, sort_keys=True)); b.Add(t); log['added'] += 1
b.Save(sys.argv[2]); json.dump(log, open(sys.argv[2] + '.log.json', 'w'), indent=1); print('edit', log['added'], 'items;', len(log['texts']), 'texts')
