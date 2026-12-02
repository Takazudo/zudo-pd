"""Make the -12 V hand-route package board from the J6 / J7 candidate (pinned pcbnew). usage: make_package.py CANDIDATE.kicad_pcb OUT.kicad_pcb guide.json

Removes only the candidate's -12 V strip branch to J6.2, so that J6.2 is left unrouted, and adds a reference drawing of
the DS-263 plan (trunk sections, via groups, hop marks, keep-clear boxes) on User.1 in one group named M12_HAND_ROUTE_GUIDE. Nothing else is edited; zones are refilled afterwards by the pinned kicad-cli.
"""
import json, sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); g = json.load(open(sys.argv[3])); mm = p.FromMM
V = lambda q: p.VECTOR2I(mm(q[0]), mm(q[1])); L = b.GetLayerID('User.1')
removed = []
for r in g['remove']:
    hit = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetNetname() == r['net'] and b.GetLayerName(t.GetLayer()) == r['l']
           and abs(p.ToMM(t.GetWidth()) - r['w']) < 1e-6 and {(round(p.ToMM(t.GetStart().x), 3), round(p.ToMM(t.GetStart().y), 3)), (round(p.ToMM(t.GetEnd().x), 3), round(p.ToMM(t.GetEnd().y), 3))}
           == {tuple(round(v, 3) for v in r['a']), tuple(round(v, 3) for v in r['b'])}]
    assert len(hit) == 1, r
    removed.append(r); b.Remove(hit[0])
grp = p.PCB_GROUP(b); grp.SetName('M12_HAND_ROUTE_GUIDE'); b.Add(grp)
def add(item): b.Add(item); grp.AddItem(item)
def line(a, c, w=0.15):
    s = p.PCB_SHAPE(b); s.SetShape(p.SHAPE_T_SEGMENT); s.SetLayer(L); s.SetStart(V(a)); s.SetEnd(V(c)); s.SetWidth(mm(w)); add(s)
def text(q, t, size=1.0):
    x = p.PCB_TEXT(b); x.SetText(t); x.SetLayer(L); x.SetPosition(V(q)); x.SetTextSize(p.VECTOR2I(mm(size), mm(size))); x.SetTextThickness(mm(size * 0.15)); add(x)
def circle(q, r):
    s = p.PCB_SHAPE(b); s.SetShape(p.SHAPE_T_CIRCLE); s.SetLayer(L); s.SetCenter(V(q)); s.SetEnd(V([q[0] + r, q[1]])); s.SetWidth(mm(0.12)); add(s)
for n_, s_ in enumerate(g['sections'], 1):   # DS-263 plan: centre line of each trunk section, labelled with its layer and width
    for a, c in zip(s_['points'], s_['points'][1:]): line(a, c, 0.3)
    m = s_['points'][len(s_['points']) // 2]; text([m[0] + 1.5, m[1] - 1.5], 'S%d %s %.1f mm' % (n_, s_['layer'], s_['width_mm']), 1.0)
for n_, v_ in enumerate(g['via_groups'], 1):
    for q in v_['vias']: circle(q, 0.4)
    text([v_['at'][0] + 2.2, v_['at'][1] + 1.6], 'G%d 4 vias' % n_, 0.9)
text([96.54, -9.0], 'ROUTE BEGIN: J6 pad 2')
e_ = g['sections'][-1]['points'][-1]; text([e_[0] + 4.5, e_[1] + 2.0], 'ROUTE END: via (59.4, 48.0)')
for name, bx in g['boxes'].items():
    for a, c in (((bx[0], bx[1]), (bx[2], bx[1])), ((bx[2], bx[1]), (bx[2], bx[3])), ((bx[2], bx[3]), (bx[0], bx[3])), ((bx[0], bx[3]), (bx[0], bx[1]))): line(a, c, 0.2)
    text([(bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2], 'KEEP CLEAR\n' + name, 0.9)
for net, m_ in sorted(g['marks'].items()):
    circle(m_['at'], 0.7); text([m_['at'][0] + 1.0, m_['at'][1] - 1.0], net, 0.7)
b.Save(sys.argv[2])
json.dump({'removed_tracks': removed, 'guide_items': len(list(grp.GetItems())), 'guide_layer': 'User.1', 'guide_group': 'M12_HAND_ROUTE_GUIDE'}, open(sys.argv[2] + '.log.json', 'w'), indent=1)
print('removed', len(removed), 'guide items', len(grp.GetItems()))
