"""B20 upper-edge extension: geometry edit with pinned pcbnew. usage: edit.py IN OUT placed.json DELTA [removed_vias.json]"""
import json, math, sys
import wx; _a = wx.App(False)
import pcbnew as p
import os
sys.path.insert(0, os.path.join(os.getcwd(), 'scripts/pcb/board-b20'))
from deterministic_ids import stable_id
src, dst, placed, D = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3])), float(sys.argv[4])
b = p.LoadBoard(src)
MM = p.FromMM; V = lambda x, y: p.VECTOR2I(MM(x), MM(y)); P2 = lambda v: (p.ToMM(v.x), p.ToMM(v.y))
REAR = ['C44','C45','CDG12','CDG5','D4','D5','Q13','Q51','Q52','Q55','Q7','Q8','Q9','R76','R81','R82','RDG12','RDG5',
        'RSQ1','RSQ2','RSQ3','RSQ4','RX12','RX5','RXN2','RXN3']
EXCL = {'P12_DX','P5_DX','M12_DX','M12_DXA','M12_DXB','P12_DG','P5_DG','SEQ_EN_N','SEQ_G','SEQ_PD','SEQ_RG','SEQ_Z'}
fps = {f.GetReference(): f for f in b.GetFootprints()}
log = {'delta': D}
# 1. outline
n = 0
for d in b.GetDrawings():
    if d.GetLayer() == p.Edge_Cuts:
        s, e = P2(d.GetStart()), P2(d.GetEnd())
        if abs(s[1]) < 1e-6: d.SetStart(V(s[0], -D)); n += 1
        if abs(e[1]) < 1e-6: d.SetEnd(V(e[0], -D)); n += 1
log['edge_endpoints_moved'] = n
# 2. GND pours
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetname() != 'GND': continue
    ol = z.Outline(); k = 0
    for i in range(ol.TotalVertices()):
        q = ol.CVertex(i)
        if abs(p.ToMM(q.y) + 0.025) < 1e-6: ol.SetVertex(i, V(p.ToMM(q.x), -D - 0.025)); k += 1
    assert k == 2, (z.GetZoneName(), k)
# 3. old pad geometry of moved parts (for copper cleanup) and probe attachments
moved = {q['ref'] for q in placed}
old_pads = []
for r in moved:
    for pd in fps[r].Pads():
        old_pads.append((pd.GetNetname(), pd.GetBoundingBox(), pd.GetLayerSet()))
tracks = list(b.GetTracks())
stubs = []
for r in ('P1', 'TP3', 'TP4', 'TP5'):
    for pd in fps[r].Pads():
        net = pd.GetNetname()
        if not net or net.startswith('unconnected'): continue
        bb = pd.GetBoundingBox(); bb.Inflate(MM(0.15))
        for t in tracks:
            if t.Type() != p.PCB_TRACE_T or t.GetNetname() != net or t.GetLayer() != p.F_Cu: continue
            for e in (t.GetStart(), t.GetEnd()):
                if bb.Contains(e):
                    c = P2(pd.GetPosition()); stubs.append((net, P2(e), (c[0], c[1] - D), p.ToMM(t.GetWidth())))
# 4. move shifted items
for r in ('H4', 'H7', 'P1', 'TP3', 'TP4', 'TP5'):
    f = fps[r]; x, y = P2(f.GetPosition()); f.SetPosition(V(x, y - D))
for d in b.GetDrawings():
    if isinstance(d, p.PCB_TEXT) and d.GetText().startswith('P1 LEFT>RIGHT'):
        x, y = P2(d.GetPosition()); d.SetPosition(V(x, y - D))
for net, a, c, w in stubs:
    t = p.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(p.F_Cu); t.SetNet(b.FindNet(net)); stable_id(t, 'b20-upper-edge-probe-stub', net, a, c); b.Add(t)
log['probe_stubs'] = stubs
# 5. copper cleanup: exclusive nets, and shared-net tracks/vias ending on an old pad of a moved part
kill = []
for t in tracks:
    net = t.GetNetname()
    if net in EXCL: kill.append(t); continue
    pts = [t.GetPosition()] if t.Type() == p.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
    for pn, bb, ls in old_pads:
        if pn != net: continue
        if t.Type() != p.PCB_VIA_T and not ls.Contains(t.GetLayer()): continue
        if any(bb.Contains(q) for q in pts):
            if t.Type() == p.PCB_VIA_T and net == 'GND': break
            kill.append(t); break
# GND vias that the new front pads would short (computed host-side)
rmv = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else []
for x, y in rmv:
    hit = [t for t in tracks if t.Type() == p.PCB_VIA_T and t not in kill and abs(p.ToMM(t.GetPosition().x) - x) < .02 and abs(p.ToMM(t.GetPosition().y) - y) < .02]
    assert len(hit) == 1, (x, y); kill.append(hit[0])
kill = list({id(t): t for t in kill}.values())
log['removed_copper'] = len(kill)
for t in kill: b.Delete(t)
# 6. place parts on F.Cu, keeping native identity
for q in placed:
    f = fps[q['ref']]
    if f.IsFlipped(): f.Flip(f.GetPosition(), False)
    f.SetPosition(V(q['at'][0], q['at'][1])); f.SetOrientationDegrees(q['at'][2])
    assert not f.IsFlipped()
b.Save(dst)
json.dump(log, open(dst + '.log.json', 'w'), indent=1)
print('edit', json.dumps({k: (v if k != 'probe_stubs' else len(v)) for k, v in log.items()}))
