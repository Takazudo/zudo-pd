import pcbnew as p, sys, json
def cu(f):
    b = p.LoadBoard(f); s = set()
    for t in b.GetTracks():
        v = t.Type() == p.PCB_VIA_T
        s.add(('via' if v else 'trk', t.GetNetname(), '' if v else b.GetLayerName(t.GetLayer()), p.ToMM(t.GetStart().x), p.ToMM(t.GetStart().y), p.ToMM(t.GetEnd().x), p.ToMM(t.GetEnd().y), p.ToMM(t.GetWidth(p.F_Cu) if v else t.GetWidth())))
    return s
a = cu(sys.argv[1]); c = cu(sys.argv[2])
json.dump({'removed': sorted(a - c), 'added': sorted(c - a)}, open(sys.argv[3], 'w'), indent=0)
print(len(a - c), len(c - a))
