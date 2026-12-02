"""Dump what the J6 / J7 move verifier compares. usage: dump_t.py BOARD.kicad_pcb OUT.json"""
import json, sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); mm = lambda v: round(p.ToMM(v), 4)
out = {'footprints': {}, 'tracks': [], 'vias': [], 'texts': [], 'zones': [], 'edge': []}
for f in b.GetFootprints():
    cy = f.GetCourtyard(p.B_CrtYd if f.IsFlipped() else p.F_CrtYd).BBox()
    out['footprints'][f.GetReference()] = {
        'at': [mm(f.GetPosition().x), mm(f.GetPosition().y), f.GetOrientationDegrees()], 'side': 'B' if f.IsFlipped() else 'F',
        'footprint': str(f.GetFPID().GetLibItemName()), 'uuid': f.m_Uuid.AsString(),
        'courtyard': [mm(cy.GetLeft()), mm(cy.GetTop()), mm(cy.GetRight()), mm(cy.GetBottom())],
        'pads': {q.GetNumber(): {'net': q.GetNetname(), 'at': [mm(q.GetPosition().x), mm(q.GetPosition().y)], 'drill': mm(q.GetDrillSize().x),
                                 'size': [mm(q.GetSize(p.F_Cu).x), mm(q.GetSize(p.F_Cu).y)]} for q in f.Pads()}}
for t in b.GetTracks():
    if t.Type() == p.PCB_VIA_T: out['vias'].append([t.GetNetname(), mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(p.F_Cu)), mm(t.GetDrillValue()), t.m_Uuid.AsString()])
    else: out['tracks'].append([t.GetNetname(), t.GetLayerName(), mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()), t.m_Uuid.AsString()])
for d in b.GetDrawings():
    if isinstance(d, p.PCB_TEXT):
        r = d.GetBoundingBox()
        out['texts'].append({'text': d.GetText(), 'layer': d.GetLayerName(), 'at': [mm(d.GetPosition().x), mm(d.GetPosition().y)], 'angle': d.GetTextAngle().AsDegrees(),
                             'mirrored': bool(d.IsMirrored()), 'size': mm(d.GetTextSize().x), 'thickness': mm(d.GetTextThickness()), 'uuid': d.m_Uuid.AsString(),
                             'bbox': [mm(r.GetLeft()), mm(r.GetTop()), mm(r.GetRight()), mm(r.GetBottom())]})
    elif d.GetLayer() == p.Edge_Cuts: out['edge'].append([mm(d.GetStart().x), mm(d.GetStart().y), mm(d.GetEnd().x), mm(d.GetEnd().y)])
for z in b.Zones():
    o = z.Outline().Outline(0)
    out['zones'].append({'name': z.GetZoneName(), 'net': z.GetNetname(), 'rule': bool(z.GetIsRuleArea()), 'layers': [b.GetLayerName(l) for l in z.GetLayerSet().Seq()],
                         'outline': [[mm(o.CPoint(i).x), mm(o.CPoint(i).y)] for i in range(o.PointCount())]})
json.dump(out, open(sys.argv[2], 'w'), indent=0, sort_keys=True)
