import sys,json; sys.path.insert(0,'tmp/b20x'); import b20xlib as L
from shapely.geometry import Point
D=float(sys.argv[1]); g=json.load(open('tmp/b20x/base.json')); pl=json.load(open(f'tmp/b20x/placed-{D:g}.json'))
b=L.Board('tmp/b20x/base.json',D); rm=set()
for q in pl:
    part=L.part_geom(q['ref'],*q['at'],b.nets[q['ref']])
    for v in g['vias']:
        c=Point(v['c']).buffer(v['d']/2)
        if any(pd['net']!=v['net'] and c.distance(pd['poly'])<0.25 for pd in part['pads']): rm.add(tuple(v['c']))
print(sorted(rm)); json.dump([list(r) for r in sorted(rm)],open(f'tmp/b20x/rmvias-{D:g}.json','w'))
