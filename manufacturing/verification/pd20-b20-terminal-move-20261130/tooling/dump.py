import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
def bb(x): r=x.GetBoundingBox(); return [mm(r.GetLeft()),mm(r.GetTop()),mm(r.GetRight()),mm(r.GetBottom())]
out={'fps':[],'tracks':[],'vias':[],'zones':[],'drawings':[]}
for fp in b.GetFootprints():
    cy = fp.GetCourtyard(pcbnew.F_CrtYd if not fp.IsFlipped() else pcbnew.B_CrtYd)
    cpts=[]
    if cy.OutlineCount():
        ol=cy.Outline(0); cpts=[[mm(ol.CPoint(i).x),mm(ol.CPoint(i).y)] for i in range(ol.PointCount())]
    pads=[]
    for p in fp.Pads():
        pads.append({'num':p.GetNumber(),'net':p.GetNetname(),'bbox':bb(p),'c':[mm(p.GetPosition().x),mm(p.GetPosition().y)],
          'drill':mm(p.GetDrillSize().x) if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH,pcbnew.PAD_ATTRIB_NPTH) else 0,
          'layers':[l for l,i in (('F',pcbnew.F_Cu),('B',pcbnew.B_Cu)) if p.IsOnLayer(i)]})
    out['fps'].append({'ref':fp.GetReference(),'val':fp.GetValue(),'fp':str(fp.GetFPID().GetLibItemName()),'side':'B' if fp.IsFlipped() else 'F',
      'x':mm(fp.GetPosition().x),'y':mm(fp.GetPosition().y),'rot':fp.GetOrientationDegrees(),'cy':cpts,'pads':pads,
      'dnp':fp.IsDNP(),'smd':bool(fp.GetAttributes() & pcbnew.FP_SMD),'bom_ex':fp.IsExcludedFromBOM(),'pos_ex':fp.IsExcludedFromPosFiles()})
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA':
        out['vias'].append({'c':[mm(t.GetPosition().x),mm(t.GetPosition().y)],'d':mm(t.GetWidth(pcbnew.F_Cu)),'drill':mm(t.GetDrillValue()),'net':t.GetNetname(),'uuid':t.m_Uuid.AsString()})
    elif t.GetClass()=='PCB_TRACK':
        out['tracks'].append({'a':[mm(t.GetStart().x),mm(t.GetStart().y)],'b':[mm(t.GetEnd().x),mm(t.GetEnd().y)],'w':mm(t.GetWidth()),'l':t.GetLayerName(),'net':t.GetNetname()})
    else: out.setdefault('other',[]).append(t.GetClass())
for z in b.Zones():
    ol=z.Outline().Outline(0)
    out['zones'].append({'name':z.GetZoneName(),'net':z.GetNetname(),'layers':[b.GetLayerName(l) for l in z.GetLayerSet().Seq()],'rule':z.GetIsRuleArea(),
      'pts':[[mm(ol.CPoint(i).x),mm(ol.CPoint(i).y)] for i in range(ol.PointCount())],'prio':z.GetAssignedPriority()})
for d in b.GetDrawings():
    e={'cls':d.GetClass(),'layer':d.GetLayerName(),'bbox':bb(d)}
    if hasattr(d,'GetText'): e['text']=d.GetText(); e['pos']=[mm(d.GetPosition().x),mm(d.GetPosition().y)]
    out['drawings'].append(e)
json.dump(out,open(sys.argv[2],'w'))
