import pcbnew as p, json
b = p.LoadBoard('boards/board-b20-m12-hand-route-candidate/board-b20-draft.kicad_pcb')
out = {'tracks': [], 'vias': [], 'pads': []}
for t in b.GetTracks():
    if t.Type() == p.PCB_VIA_T:
        out['vias'].append({'n': t.GetNetname(), 'at': [p.ToMM(t.GetPosition().x), p.ToMM(t.GetPosition().y)], 'd': p.ToMM(t.GetWidth(p.F_Cu)), 'drill': p.ToMM(t.GetDrillValue())})
    else:
        out['tracks'].append({'n': t.GetNetname(), 'l': b.GetLayerName(t.GetLayer()), 'w': p.ToMM(t.GetWidth()), 'a': [p.ToMM(t.GetStart().x), p.ToMM(t.GetStart().y)], 'b': [p.ToMM(t.GetEnd().x), p.ToMM(t.GetEnd().y)]})
for f in b.GetFootprints():
    for pad in f.Pads():
        bb = pad.GetBoundingBox()
        out['pads'].append({'ref': f.GetReference(), 'pad': pad.GetNumber(), 'n': pad.GetNetname(), 'at': [p.ToMM(pad.GetPosition().x), p.ToMM(pad.GetPosition().y)], 'bb': [p.ToMM(bb.GetLeft()), p.ToMM(bb.GetTop()), p.ToMM(bb.GetRight()), p.ToMM(bb.GetBottom())],
          'layers': [b.GetLayerName(l) for l in pad.GetLayerSet().CuStack()], 'drill': p.ToMM(pad.GetDrillSize().x)})
json.dump(out, open('tmp/b20t/hr/pkg.geom.json', 'w'))
print(len(out['tracks']), len(out['vias']), len(out['pads']))
