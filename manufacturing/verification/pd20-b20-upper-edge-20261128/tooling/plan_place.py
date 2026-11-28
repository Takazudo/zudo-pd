import sys, json; sys.path.insert(0, 'tmp/b20x'); import b20xlib as L
D = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
b = L.Board('tmp/b20x/base.json', D)
# cluster A (hand placed near J7, checked)
A = [('RX5', 3.25, 71.15, 90), ('RX12', 8.15, 71.15, 90), ('Q51', 13.4, 75.3, 180), ('Q52', 9.4, 79.6, 90)]
for ref, x, y, r in A:
    p = L.part_geom(ref, x, y, r, b.nets[ref]); rem = b.check(p)
    print(ref, (x, y, r), 'OK rm %d' % len(rem) if rem is not None else ('BLOCKED', b.why(p)))
    b.placed.append(p)
reg = lambda *a: a
SA = (11, 72, 23, 84.5)
planA = [dict(ref='RDG12', region=SA, w={'DIS_P': 0.3}), dict(ref='CDG12', region=SA), dict(ref='RDG5', region=SA, w={'DIS_P': 0.3}), dict(ref='CDG5', region=SA)]
L.place(b, planA, step=0.2)
T = -D + 0.5
S = (8, T, 54, 1.0)
plan = [dict(ref='Q55', region=(40, T, 54, 1), rots=(180,), attract={'M12_OUT': [(50, 22)]}, w={'M12_OUT': 0.2}, ypull=1.0),
        dict(ref='RXN3', region=S, rots=(0,), w={'M12_DX': 3}),
        dict(ref='RXN2', region=S, rots=(0,), w={'M12_DXB': 3}),
        dict(ref='R76', region=S, rots=(0,), w={'M12_DXA': 3}),
        dict(ref='D4', region=S), dict(ref='C44', region=S), dict(ref='C45', region=S), dict(ref='Q9', region=S),
        dict(ref='RSQ3', region=S), dict(ref='Q13', region=S), dict(ref='RSQ4', region=S), dict(ref='D5', region=S),
        dict(ref='RSQ2', region=S), dict(ref='Q8', region=S, attract={'DIS_P': [(34.5, 10.3)]}, w={'DIS_P': 0.3}),
        dict(ref='RSQ1', region=S), dict(ref='Q7', region=S), dict(ref='R82', region=S),
        dict(ref='R81', region=S, attract={'P12_OUT': [(43.8, 5.5)]}, w={'P12_OUT': 0.3}),
        dict(ref='CSO3', region=(8, T, 102, 1), attract={'P5_SUP': [(23.4, 10.0), (27.4, 8.2)]}, w={'P5_SUP': 0.2}),
        dict(ref='C19', region=(8, T, 102, 1), attract={'P5_SUP': [(23.4, 10.0)]}, w={'P5_SUP': 0.2}),
        dict(ref='C23', region=(8, T, 102, 1), attract={'P5_SUP': [(23.4, 10.0)]}, w={'P5_SUP': 0.2})]
res = L.place(b, plan, step=0.25)
json.dump([{'ref': p['ref'], 'at': p['at']} for p in b.placed], open('tmp/b20x/placed-%g.json' % D, 'w'))
