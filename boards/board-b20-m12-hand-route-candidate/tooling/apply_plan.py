"""Apply a DS-263 plan (trunk + hops) to a copy of the package board for a paper check with the pinned DRC. usage: apply_plan.py IN.kicad_pcb hops.json OUT.kicad_pcb
The result is a check board only; the delivered package board stays unrouted."""
import json, sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); H = json.load(open(sys.argv[2])); mm = p.FromMM; V = lambda q: p.VECTOR2I(mm(q[0]), mm(q[1]))
R = lambda v: round(p.ToMM(v), 3)
def track(net, l, w, a, c):
    t = p.PCB_TRACK(b); t.SetStart(V(a)); t.SetEnd(V(c)); t.SetWidth(mm(w)); t.SetLayer(b.GetLayerID(l)); t.SetNet(b.FindNet(net)); b.Add(t)
def via(net, at):
    t = p.PCB_VIA(b); t.SetPosition(V(at)); t.SetWidth(mm(0.8)); t.SetDrill(mm(0.3)); t.SetLayerPair(p.F_Cu, p.B_Cu); t.SetNet(b.FindNet(net)); b.Add(t)
n = {'deleted': 0, 'tracks': 0, 'vias': 0}
TRK = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T]; kill = []
for pl in H['nets']:
    for d in pl['delete']:
        hit = [t for t in TRK if t.GetNetname() == pl['net'] and b.GetLayerName(t.GetLayer()) == d['l']
               and {(R(t.GetStart().x), R(t.GetStart().y)), (R(t.GetEnd().x), R(t.GetEnd().y))} == {tuple(round(v, 3) for v in d['a']), tuple(round(v, 3) for v in d['b'])}]
        assert len(hit) == 1, (pl['net'], d); kill.append(hit[0])
VIA = [t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T]
for pl in H['nets']:
    for v in pl.get('delete_vias', []):
        hit = [t for t in VIA if t.GetNetname() == pl['net'] and abs(R(t.GetPosition().x) - v[0]) < 0.002 and abs(R(t.GetPosition().y) - v[1]) < 0.002]
        assert len(hit) == 1, (pl['net'], v); kill.append(hit[0])
for t in kill: b.Remove(t); n['deleted'] += 1
for pl in H['nets']:
    for d in pl['draw']: track(pl['net'], d['l'], d['w'], d['a'], d['b']); n['tracks'] += 1
    for v in pl['new_vias']: via(pl['net'], v); n['vias'] += 1
for i in H['trunk']:
    if i['k'] == 't': track('M12_OUT', i['l'], i['w'], i['a'], i['b']); n['tracks'] += 1
    else:
        for v in i['vias']: via('M12_OUT', v); n['vias'] += 1
b.Save(sys.argv[3]); print(n)
