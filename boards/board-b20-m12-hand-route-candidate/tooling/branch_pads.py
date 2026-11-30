"""Pads of a net that lose their track / zone connection to a source pad when one track segment is taken out (pinned pcbnew connectivity).
usage: branch_pads.py BOARD NET x1 y1 x2 y2 LAYER SRC_REF SRC_PAD OUT.json"""
import json, sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); NET = sys.argv[2]; A = (float(sys.argv[3]), float(sys.argv[4])); B = (float(sys.argv[5]), float(sys.argv[6])); LAY = sys.argv[7]
R = lambda v: (round(p.ToMM(v.x), 3), round(p.ToMM(v.y), 3))
hit = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetNetname() == NET and b.GetLayerName(t.GetLayer()) == LAY and {R(t.GetStart()), R(t.GetEnd())} == {A, B}]
assert len(hit) == 1
def clusters():
    conn = b.GetConnectivity(); conn.Build(b)
    pads = [pd for f in b.GetFootprints() for pd in f.Pads() if pd.GetNetname() == NET]
    src = [pd for pd in pads if pd.GetParentFootprint().GetReference() == sys.argv[8] and pd.GetNumber() == sys.argv[9]][0]
    seen = {src.m_Uuid.AsString()}; st = [src]; reached = set()
    while st:
        it = st.pop()
        if it.Type() == p.PCB_PAD_T: reached.add(it.GetParentFootprint().GetReference() + '.' + it.GetNumber())
        for n in conn.GetConnectedItems(it, p.EXCLUDE_ZONES if False else 0):
            k = n.m_Uuid.AsString()
            if k not in seen: seen.add(k); st.append(n.Cast() if hasattr(n, 'Cast') else n)
    allp = {pd.GetParentFootprint().GetReference() + '.' + pd.GetNumber() for pd in pads}
    return allp, reached
allp, r0 = clusters(); b.Remove(hit[0]); _, r1 = clusters()
zones = [(z.GetNetname(), b.GetLayerName(z.GetLayer())) for z in b.Zones() if z.GetNetname() == NET]
res = {'net': NET, 'zones_of_the_net': zones, 'pads': len(allp), 'reached_from_source_before': len(r0), 'not_reached_before': sorted(allp - r0), 'pads_behind_the_segment': sorted(r0 - r1)}
json.dump(res, open(sys.argv[10], 'w'), indent=1); print(res)
