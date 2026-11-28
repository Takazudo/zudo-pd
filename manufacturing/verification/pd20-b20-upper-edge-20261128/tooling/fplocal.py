import json, sys, pcbnew as p
b=p.LoadBoard(sys.argv[1]); refs=sys.argv[3].split(','); mm=p.ToMM
out={}
for fp in b.GetFootprints():
    if fp.GetReference() not in refs: continue
    f=p.FOOTPRINT(fp)
    if f.IsFlipped(): f.Flip(f.GetPosition(), p.FLIP_DIRECTION_TOP_BOTTOM if hasattr(p,'FLIP_DIRECTION_TOP_BOTTOM') else False)
    f.SetOrientationDegrees(0); f.SetPosition(p.VECTOR2I(0,0))
    cy=f.GetCourtyard(p.F_CrtYd); ol=cy.Outline(0)
    pads=[]
    for q in f.Pads():
        poly=q.GetEffectivePolygon(p.F_Cu) if q.IsOnLayer(p.F_Cu) else None
        pts=[]
        if poly is not None and poly.OutlineCount():
            o=poly.Outline(0); pts=[[mm(o.CPoint(i).x),mm(o.CPoint(i).y)] for i in range(o.PointCount())]
        pads.append({'num':q.GetNumber(),'net':q.GetNetname(),'c':[mm(q.GetPosition().x),mm(q.GetPosition().y)],'poly':pts,'drill':mm(q.GetDrillSize().x) if q.GetAttribute()!=p.PAD_ATTRIB_SMD else 0})
    out[fp.GetReference()]={'fp':str(fp.GetFPID().GetLibItemName()),'cy':[[mm(ol.CPoint(i).x),mm(ol.CPoint(i).y)] for i in range(ol.PointCount())],'pads':pads}
json.dump(out,open(sys.argv[2],'w'))
print(len(out))
