"""DS-263 trunk search: M12_OUT from the trunk stub beside Q6 to J6.2 on B.Cu / F.Cu (1.5 mm) and In2.Cu (wide), usage: trunk2.py geom.json cfg.json out.json

0.1 mm grid, octilinear, clearance 0.20 + 0.05 mm margin. Each layer change is a 2 x 2 group of 0.8 / 0.3 mm vias at 1.0 mm
pitch. Thin tracks of other nets (at most 0.25 mm, not in `keep`) may be crossed at a cost; all other copper, the rule
areas, the hot-loop boxes and the board edge are fixed. At most `max_changes` layer changes. Deterministic.
"""
import heapq, json, math, sys
import numpy as np
G = json.load(open(sys.argv[1])); cfg = json.load(open(sys.argv[2]))
X0, Y0, X1, Y1 = cfg['region']; S = 0.1; NX, NY = int(round((X1 - X0) / S)) + 1, int(round((Y1 - Y0) / S)) + 1
gx, gy = np.meshgrid(X0 + S * np.arange(NX), Y0 + S * np.arange(NY), indexing='ij')
CLR, VR, NET = cfg.get('clr', 0.25), 0.4, 'M12_OUT'; Wd = cfg['width']; LAY = list(Wd); KEEP = set(cfg['keep']); WT = cfg.get('weight', {})
def seg(a, b, r):
    x0, x1, y0, y1 = min(a[0], b[0]) - r, max(a[0], b[0]) + r, min(a[1], b[1]) - r, max(a[1], b[1]) + r
    i0, i1, j0, j1 = max(0, int((x0 - X0) / S) - 1), min(NX, int((x1 - X0) / S) + 3), max(0, int((y0 - Y0) / S) - 1), min(NY, int((y1 - Y0) / S) + 3)
    m = np.zeros((NX, NY), bool)
    if i0 >= i1 or j0 >= j1: return m
    X, Y = gx[i0:i1, j0:j1], gy[i0:i1, j0:j1]; dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = np.zeros_like(X) if L2 == 0 else np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / L2, 0, 1)
    m[i0:i1, j0:j1] = (X - a[0] - t * dx) ** 2 + (Y - a[1] - t * dy) ** 2 < r * r; return m
def rect(b, r):
    ddx = np.maximum(np.maximum(b[0] - gx, gx - b[2]), 0); ddy = np.maximum(np.maximum(b[1] - gy, gy - b[3]), 0); return ddx ** 2 + ddy ** 2 < r * r
SWN = {'A_SW', 'B_SW', 'C_SW', 'SUP_SW'}
soft_ok = lambda t: t['w'] <= 0.25 + 1e-9 and t['n'] not in KEEP
def obst(half, l):
    hard = np.zeros((NX, NY), bool); soft = np.zeros((NX, NY), np.float32)
    for t in G['tracks']:
        if t['n'] == NET or (l and t['l'] != l): continue
        m = seg(t['a'], t['b'], t['w'] / 2 + CLR + half)
        if soft_ok(t): soft = np.maximum(soft, m * np.float32(WT.get(t['n'], 1)))
        else: hard |= m
    for v in G['vias']:
        if v['n'] != NET: hard |= seg(v['at'], v['at'], v['d'] / 2 + CLR + half)
    for p in G['pads']:
        if p['n'] == NET: continue
        if p['drill'] > 0 or not l or l in p['layers']: hard |= rect(p['bb'], CLR + half + (0.05 if p['drill'] > 0 else 0))
    for bx in cfg['boxes'] + cfg['rule_areas']: hard |= rect(bx, half + 0.05)
    for sb in cfg.get('own_keepout_boxes', []):   # M12_OUT copper that must not be merged into the trunk (the discharge-cell feed)
        inb = lambda q: sb[0] <= q[0] <= sb[2] and sb[1] <= q[1] <= sb[3]
        for t in G['tracks']:
            if t['n'] == NET and (not l or t['l'] == l) and (inb(t['a']) or inb(t['b'])): hard |= seg(t['a'], t['b'], t['w'] / 2 + CLR + half)
        for v in G['vias']:
            if v['n'] == NET and inb(v['at']): hard |= seg(v['at'], v['at'], v['d'] / 2 + CLR + half)
        for p in G['pads']:
            if p['n'] == NET and inb(p['at']) and (p['drill'] > 0 or not l or l in p['layers']): hard |= rect(p['bb'], CLR + half)
    ka = cfg.get('sw_keepaway', 0)   # same-layer distance of the trunk from switch-node copper and inductor pads
    if ka:
        for t in G['tracks']:
            if t['n'] in SWN and (not l or t['l'] == l): hard |= seg(t['a'], t['b'], t['w'] / 2 + ka + half)
        for p in G['pads']:
            if (p['n'] in SWN or (p['ref'][0] == 'L' and p['ref'][1:].isdigit())) and (not l or l in p['layers'] or p['drill'] > 0): hard |= rect(p['bb'], ka + half)
    e = 0.3 + half + 0.05; ex0, ey0, ex1, ey1 = cfg['outline']
    hard |= (gx < ex0 + e) | (gx > ex1 - e) | (gy < ey0 + e) | (gy > ey1 - e); return hard, soft
th, ts = {}, {}
for l in LAY: th[l], ts[l] = obst(Wd[l] / 2, l)
vh, vs = obst(VR, None)
OFFS = [(ox, oy) for ox in (-9, -7, -5, -4, -2, 0) for oy in (-9, -7, -5, -4, -2, 0)]   # the node lies inside a 2 x 2 via block of 0.9 mm pitch
def shift(m, dx, dy):
    o = np.zeros_like(m); o[max(0, -dx):NX - max(0, dx), max(0, -dy):NY - max(0, dy)] = m[max(0, dx):NX - max(0, -dx), max(0, dy):NY - max(0, -dy)]; return o
def blocks(bad):
    ok = ~bad; return ok & shift(ok, 9, 0) & shift(ok, 0, 9) & shift(ok, 9, 9)   # [a, b]: vias at (a, b), (a+9, b), (a, b+9), (a+9, b+9) are all clear
def node_map(b4):
    m = np.zeros((NX, NY), bool)
    for ox, oy in OFFS: m |= shift(b4, ox, oy)
    return m
MAPS = {}
def maps(l, l2):
    key_ = tuple(sorted(k_ for k_ in (l, l2) if Wd[k_] < 2.0))
    if key_ not in MAPS:
        outer = np.zeros((NX, NY), bool)
        for k_ in key_: outer |= th[k_]
        bc, ba = blocks(vh | outer | (vs > 0)), blocks(vh | outer); MAPS[key_] = (bc, ba, node_map(bc), node_map(ba))
    return MAPS[key_]
def group_ok(i, j, l, l2):
    bc, ba, nc, na = maps(l, l2)
    if nc[i, j]: return 0.0
    if na[i, j] and not cfg.get('via_groups_cross_nothing'): return 2.0
    return None
def group_at(i, j, l, l2):
    bc, ba, nc, na = maps(l, l2)
    for b4 in (bc, ba):
        for ox, oy in OFFS:
            a, b = i + ox, j + oy
            if 0 <= a < NX and 0 <= b < NY and b4[a, b]: return [(ox, oy), (ox + 9, oy), (ox, oy + 9), (ox + 9, oy + 9)]
ix = lambda q: (int(round((q[0] - X0) / S)), int(round((q[1] - Y0) / S)))
gi, gj = ix(cfg['goal']); SOFT, VIA, MAXC = cfg['soft_cost'], cfg['via_cost'], cfg['max_changes']; LC = cfg.get('layer_cost', {})
pq, best, prev = [], {}, {}
for q in cfg['sources']:
    i, j = ix(q[:2])
    if not th[q[2]][i, j]: st = (i, j, q[2], 0); best[st] = 0; heapq.heappush(pq, (0, 0, st))
assert pq, 'every source blocked'
h = lambda i, j: (10 * max(abs(i - gi), abs(j - gj)) + 4 * min(abs(i - gi), abs(j - gj))) * cfg.get('h_scale', 1.0)
MOV = [(1, 0, 10), (-1, 0, 10), (0, 1, 10), (0, -1, 10), (1, 1, 14), (1, -1, 14), (-1, 1, 14), (-1, -1, 14)]
end = None; pops = 0
while pq:
    f, c, st = heapq.heappop(pq)
    if c > best.get(st, 1e18): continue
    pops += 1; i, j, l, n = st
    if (i, j) == (gi, gj): end = st; break
    T, Sf, lc = th[l], ts[l], LC.get(l, 1.0); d0 = prev.get(st)
    for di, dj, k in MOV:
        a, b = i + di, j + dj
        if not (0 <= a < NX and 0 <= b < NY) or T[a, b] or (di and dj and (T[a, j] or T[i, b])): continue
        turn = 0 if d0 is None or d0[2] != l or (i - d0[0], j - d0[1]) == (di, dj) else 3
        nc = c + k * lc + Sf[a, b] * SOFT * k / 10 + turn; ns = (a, b, l, n)
        if nc < best.get(ns, 1e18): best[ns] = nc; prev[ns] = st; heapq.heappush(pq, (nc + h(a, b), nc, ns))
    if n < MAXC:
        for l2 in LAY:
            if l2 == l or th[l2][i, j]: continue
            g = group_ok(i, j, l, l2)
            if g is None: continue
            ns = (i, j, l2, n + 1); nc = c + VIA + g * SOFT * 4
            if nc < best.get(ns, 1e18): best[ns] = nc; prev[ns] = st; heapq.heappush(pq, (nc + h(i, j), nc, ns))
if end is None: print('NO ROUTE', pops); json.dump({'failed': True}, open(sys.argv[3], 'w')); sys.exit(0)
path = [end]
while path[-1] in prev: path.append(prev[path[-1]])
path = path[::-1]; P = lambda s: [round(X0 + s[0] * S, 2), round(Y0 + s[1] * S, 2)]
items, k = [], 0
while k < len(path) - 1:
    a, b = path[k], path[k + 1]
    if a[2] != b[2]:
        pat = group_at(a[0], a[1], a[2], b[2]); vs_ = [[round(P(a)[0] + di * S, 2), round(P(a)[1] + dj * S, 2)] for di, dj in pat]
        items.append({'k': 'vg', 'at': P(a), 'vias': vs_, 'from': a[2], 'to': b[2]})
        for l_ in (a[2], b[2]):   # copper from the path node to each via of the block, on both layers
            for q in vs_:
                if math.dist(q, P(a)) > 1e-6: items.append({'k': 't', 'l': l_, 'w': min(Wd[l_], 1.5), 'a': P(a), 'b': q, 'pad': True})
        k += 1; continue
    d = (b[0] - a[0], b[1] - a[1]); m = k + 1
    while m < len(path) - 1 and path[m + 1][2] == a[2] and (path[m + 1][0] - path[m][0], path[m + 1][1] - path[m][1]) == d: m += 1
    items.append({'k': 't', 'l': a[2], 'w': Wd[a[2]], 'a': P(a), 'b': P(path[m])}); k = m
by = {l: round(sum(math.dist(i['a'], i['b']) for i in items if i['k'] == 't' and i['l'] == l and not i.get('pad')), 2) for l in LAY}
def crossed(it):
    out = set()
    for t in G['tracks']:
        if t['n'] != NET and t['l'] == it['l'] and soft_ok(t):
            # centre distance test
            ccw = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
            A, B, C_, D = it['a'], it['b'], t['a'], t['b']
            def ps(p, a, b):
                dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy; tt = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)); return math.dist(p, (a[0] + tt * dx, a[1] + tt * dy))
            d = 0.0 if (A != B and C_ != D and ccw(A, B, C_) * ccw(A, B, D) < 0 and ccw(C_, D, A) * ccw(C_, D, B) < 0) else min(ps(A, C_, D), ps(B, C_, D), ps(C_, A, B), ps(D, A, B))
            if d < it['w'] / 2 + t['w'] / 2 + 0.2 - 1e-6: out.add(t['n'])
    return out
cr = {}
for it in items:
    if it['k'] == 't':
        for n in crossed(it): cr.setdefault(n, set()).add(it['l'])
print('pops', pops, 'length by layer', by, 'via groups', sum(i['k'] == 'vg' for i in items), 'crossed', {n: sorted(v) for n, v in sorted(cr.items())})
for it in items: print(' ', it['k'], it.get('l', ''), it.get('a', it.get('at')), it.get('b', it.get('to')))
json.dump({'items': items, 'length_by_layer_mm': by, 'crossed': {n: sorted(v) for n, v in sorted(cr.items())}, 'cfg': cfg}, open(sys.argv[3], 'w'), indent=1)
