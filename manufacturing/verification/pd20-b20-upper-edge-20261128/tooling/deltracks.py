"""usage: deltracks.py IN OUT spec.json  -- spec: [[net, layer, [x,y]], ...] deletes tracks of net/layer with an endpoint at x,y"""
import json, sys
import wx; _a = wx.App(False)
import pcbnew as p
b = p.LoadBoard(sys.argv[1]); spec = json.load(open(sys.argv[3])); n = 0
for net, layer, (x, y) in spec:
    for t in list(b.GetTracks()):
        if t.Type() == p.PCB_TRACE_T and t.GetNetname() == net and t.GetLayerName() == layer and any(
                abs(p.ToMM(q.x) - x) < .002 and abs(p.ToMM(q.y) - y) < .002 for q in (t.GetStart(), t.GetEnd())):
            b.Delete(t); n += 1
b.Save(sys.argv[2]); print('deleted', n)
