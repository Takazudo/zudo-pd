"""usage: apply_x.py IN OUT routes.json"""
import json, sys
import wx; _a = wx.App(False)
import pcbnew as p
import os
sys.path.insert(0, os.path.join(os.getcwd(), 'scripts/pcb/board-b20'))
from deterministic_ids import stable_id
b = p.LoadBoard(sys.argv[1]); plan = json.load(open(sys.argv[3]))
V = lambda x, y: p.VECTOR2I(p.FromMM(x), p.FromMM(y)); P2 = lambda v: (p.ToMM(v.x), p.ToMM(v.y))
near = lambda a, c, tol=0.002: abs(a[0] - c[0]) < tol and abs(a[1] - c[1]) < tol
tracks = list(b.GetTracks()); kill = []
for a, c, l, net in plan['orphans']['tracks']:
    h = [t for t in tracks if t.Type() == p.PCB_TRACE_T and t.GetNetname() == net and t.GetLayerName() == l and near(P2(t.GetStart()), a) and near(P2(t.GetEnd()), c)]
    assert len(h) == 1, (a, c, l, net, len(h)); kill += h
for c, net in plan['orphans']['vias']:
    h = [t for t in tracks if t.Type() == p.PCB_VIA_T and t.GetNetname() == net and near(P2(t.GetPosition()), c)]
    assert len(h) == 1, (c, net); kill += h
for t in kill: b.Delete(t)
for k, it in enumerate(plan['items']):
    n = b.FindNet(it[0]); assert n is not None, it[0]
    if it[1] == 't':
        t = p.PCB_TRACK(b); t.SetStart(V(*it[2])); t.SetEnd(V(*it[3])); t.SetWidth(p.FromMM(it[5]))
        t.SetLayer(b.GetLayerID(it[4])); t.SetNet(n); stable_id(t, 'b20-upper-edge', k, it); b.Add(t)
    else:
        v = p.PCB_VIA(b); v.SetPosition(V(*it[2])); v.SetWidth(p.FromMM(0.8)); v.SetDrill(p.FromMM(0.3))
        v.SetLayerPair(p.F_Cu, p.B_Cu); v.SetNet(n); stable_id(v, 'b20-upper-edge', k, it); b.Add(v)
b.Save(sys.argv[2]); print('orphans removed', len(kill), 'items added', len(plan['items']))
