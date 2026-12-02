"""Dump the saved filled copper of every zone. usage: dump_fill.py BOARD.kicad_pcb OUT.json   (pinned pcbnew; reads, never refills)"""
import json, sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); mm = lambda v: round(p.ToMM(v), 4)
out = []
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for l in z.GetLayerSet().Seq():
        s = z.GetFilledPolysList(l); polys = []
        for i in range(s.OutlineCount()):
            o = s.Outline(i)
            polys.append({'outline': [[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())],
                          'holes': [[[mm(s.Hole(i, h).CPoint(k).x), mm(s.Hole(i, h).CPoint(k).y)] for k in range(s.Hole(i, h).PointCount())] for h in range(s.HoleCount(i))]})
        out.append({'zone': z.GetZoneName(), 'net': z.GetNetname(), 'layer': b.GetLayerName(l), 'polys': polys})
json.dump(out, open(sys.argv[2], 'w'), sort_keys=True)
