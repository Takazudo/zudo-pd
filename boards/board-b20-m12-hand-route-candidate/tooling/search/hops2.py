"""Hop plan for the thin nets that the DS-263 -12 V trunk crosses on its layers. usage: hops2.py geom.json trunk.json out.json

For every B.Cu chain of another net that comes nearer than the clearance to the trunk centre line, the copper inside the
trunk's clearance envelope is cut away; the remaining pieces that still reach a via or pad of the net are joined again
by the shortest path found on F.Cu / In2.Cu / B.Cu (0.1 mm grid, octilinear, 0.20 mm clearance, 0.8 / 0.3 mm vias).
All other copper is a fixed obstacle, and each finished hop is an obstacle for the next. Zones are not modelled; the
result is a proposal until the pinned DRC has run on a board that carries it. Deterministic.
"""
import heapq, json, math, sys
import numpy as np
G = json.load(open(sys.argv[1])); TJ = json.load(open(sys.argv[2])); WJ = {'keep_clear_boxes': {str(n): b for n, b in enumerate(TJ['cfg']['boxes'])}}
S, CLR, VR = 0.1, 0.2, 0.4; LAY = ['F.Cu', 'In2.Cu', 'B.Cu']
ORDER = ['TRK12', 'TRK5', 'EN_E', 'RAMP_P5', 'SV5']; VIA_COST = 40; PAD = 14
TR = [i for i in TJ['items'] if i['k'] == 't']; TV = [v for i in TJ['items'] if i['k'] == 'vg' for v in i['vias']]
for i in TR: G['tracks'].append({'n': 'M12_OUT', 'l': i['l'], 'w': i['w'], 'a': i['a'], 'b': i['b'], 'trunk': True})
for v in TV: G['vias'].append({'n': 'M12_OUT', 'at': v, 'd': 0.8, 'drill': 0.3})
RESTRICT = {'TRK12', 'TRK5', 'EN_E', 'RAMP_P5'}; SWN = {'A_SW', 'B_SW', 'C_SW', 'SUP_SW'}; LIMV = {'TRK5': 2}
IND = {}
for p in G['pads']:
    if p['ref'][0] == 'L' and p['ref'][1:].isdigit():
        b = IND.setdefault(p['ref'], list(p['bb'])); b[0] = min(b[0], p['bb'][0]); b[1] = min(b[1], p['bb'][1]); b[2] = max(b[2], p['bb'][2]); b[3] = max(b[3], p['bb'][3])
def pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)); return math.dist(p, (a[0] + t * dx, a[1] + t * dy))
def seg_seg(a, b, c, d):
    ccw = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if a != b and c != d and ccw(a, b, c) * ccw(a, b, d) < 0 and ccw(c, d, a) * ccw(c, d, b) < 0: return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))
def inside_env(p, l, w):
    return any(i['l'] == l and pt_seg(p, i['a'], i['b']) < i['w'] / 2 + CLR + w / 2 + 0.02 for i in TR) or any(math.dist(p, v) < VR + CLR + w / 2 + 0.02 for v in TV)
def lerp(a, b, t): return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
def touch(x, y): return seg_seg(x['a'], x['b'], y['a'], y['b']) <= 0.11
def comps(items):
    par = list(range(len(items)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(len(items)):
        for j in range(i): 
            if touch(items[i], items[j]): par[f(i)] = f(j)
    out = {}
    for i in range(len(items)): out.setdefault(f(i), []).append(i)
    return sorted(out.values(), key=lambda c: min(c))
def anchored(net, it):
    L_ = it['l']
    for v in G['vias']:
        if v['n'] == net and pt_seg(v['at'], it['a'], it['b']) <= 0.45: return True
    for p in G['pads']:
        if p['n'] == net and (L_ in p['layers'] or p['drill'] > 0):
            b = p['bb']
            for q in (it['a'], it['b']):
                if b[0] - 0.05 <= q[0] <= b[2] + 0.05 and b[1] - 0.05 <= q[1] <= b[3] + 0.05: return True
    return False

def search(net, w, win, src, goals):
    X0, Y0, X1, Y1 = win; NX, NY = int(round((X1 - X0) / S)) + 1, int(round((Y1 - Y0) / S)) + 1
    gx, gy = np.meshgrid(X0 + S * np.arange(NX), Y0 + S * np.arange(NY), indexing='ij')
    def seg(a, b, r):
        dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
        t = np.zeros_like(gx) if L2 == 0 else np.clip(((gx - a[0]) * dx + (gy - a[1]) * dy) / L2, 0, 1)
        return (gx - a[0] - t * dx) ** 2 + (gy - a[1] - t * dy) ** 2 < r * r - 1e-9
    def rect(b, r):
        ddx = np.maximum(np.maximum(b[0] - gx, gx - b[2]), 0); ddy = np.maximum(np.maximum(b[1] - gy, gy - b[3]), 0); return ddx ** 2 + ddy ** 2 < r * r - 1e-9
    near = lambda a, b, m=3: not (max(a[0], b[0]) < X0 - m or min(a[0], b[0]) > X1 + m or max(a[1], b[1]) < Y0 - m or min(a[1], b[1]) > Y1 + m)
    def obst(half):
        o = {l: np.zeros((NX, NY), bool) for l in LAY}
        for t in G['tracks']:
            if t['n'] != net and t['l'] in o and near(t['a'], t['b']): o[t['l']] |= seg(t['a'], t['b'], t['w'] / 2 + CLR + half)
        if net in RESTRICT:   # DS-263: 3.0 mm from switch-node copper and from inductor footprints
            for t in G['tracks']:
                if t['n'] in SWN and near(t['a'], t['b'], 6):
                    m = seg(t['a'], t['b'], t['w'] / 2 + 3.0 + half)
                    for l in LAY: o[l] |= m
            for p in G['pads']:
                if p['n'] in SWN and near(p['bb'][:2], p['bb'][2:], 6):
                    m = rect(p['bb'], 3.0 + half)
                    for l in LAY: o[l] |= m
            for b in IND.values():
                if near(b[:2], b[2:], 6):
                    m = rect(b, 3.0 + half)
                    for l in LAY: o[l] |= m
        for v in G['vias']:
            if v['n'] != net and near(v['at'], v['at']):
                m = seg(v['at'], v['at'], v['d'] / 2 + CLR + half)
                for l in LAY: o[l] |= m
        for p in G['pads']:
            if p['n'] == net or not near(p['bb'][:2], p['bb'][2:]): continue
            m = rect(p['bb'], CLR + half)
            for l in (LAY if p['drill'] > 0 else [x for x in p['layers'] if x in o]): o[l] |= m
        for bx in WJ.get('keep_clear_boxes', {}).values():
            m = rect(bx, half)
            for l in LAY: o[l] |= m
        return o
    th = obst(w / 2); vh = obst(VR); vall = vh['F.Cu'] | vh['In2.Cu'] | vh['B.Cu']
    ix = lambda q: (int(round((q[0] - X0) / S)), int(round((q[1] - Y0) / S)))
    inside = lambda c: 0 <= c[0] < NX and 0 <= c[1] < NY
    own = {ix(v['at']) for v in G['vias'] if v['n'] == net}
    for v in G['vias']:   # leaving an own via inside its own pad is always possible
        if v['n'] == net and near(v['at'], v['at'], 0):
            m = seg(v['at'], v['at'], 0.45)
            for l in LAY: th[l] &= ~m
    gset = {ix(q[:2]) + (q[2],) for q in goals if inside(ix(q[:2]))}
    pq, best, prev = [], {}, {}
    for q in src:
        st = ix(q[:2]) + (q[2],)
        if inside(st) and not th[q[2]][st[0], st[1]] and math.dist(q[:2], [X0 + st[0] * S, Y0 + st[1] * S]) < 0.06: best[st] = 0; heapq.heappush(pq, (0, st))
    MOV = [(1, 0, 10), (-1, 0, 10), (0, 1, 10), (0, -1, 10), (1, 1, 14), (1, -1, 14), (-1, 1, 14), (-1, -1, 14)]
    end = None
    while pq:
        c, st = heapq.heappop(pq)
        if c > best[st]: continue
        if st in gset and not th[st[2]][st[0], st[1]]: end = st; break
        i, j, l = st
        for di, dj, k in MOV:
            a, b = i + di, j + dj
            if not (0 <= a < NX and 0 <= b < NY) or th[l][a, b] or (di and dj and (th[l][a, j] or th[l][i, b])): continue
            d0 = prev.get(st); turn = 0 if d0 is None or d0[2] != l or (i - d0[0], j - d0[1]) == (di, dj) else 2
            ns = (a, b, l); nc = c + k + turn
            if nc < best.get(ns, 1e18): best[ns] = nc; prev[ns] = st; heapq.heappush(pq, (nc, ns))
        free = (i, j) in own
        if free or not vall[i, j]:
            for l2 in LAY:
                ns = (i, j, l2); nc = c + (1 if free else VIA_COST * 10)
                if l2 != l and not th[l2][i, j] and nc < best.get(ns, 1e18): best[ns] = nc; prev[ns] = st; heapq.heappush(pq, (nc, ns))
    if end is None: return None
    path = [end]
    while path[-1] in prev: path.append(prev[path[-1]])
    path = path[::-1]; P = lambda s: [round(X0 + s[0] * S, 2), round(Y0 + s[1] * S, 2)]
    out, k = [], 0
    while k < len(path) - 1:
        a, b = path[k], path[k + 1]
        if a[2] != b[2]:
            if (a[0], a[1]) not in own: out.append({'k': 'v', 'at': P(a)})
            k += 1; continue
        d = (b[0] - a[0], b[1] - a[1]); m = k + 1
        while m < len(path) - 1 and path[m + 1][2] == a[2] and (path[m + 1][0] - path[m][0], path[m + 1][1] - path[m][1]) == d: m += 1
        out.append({'k': 't', 'l': a[2], 'w': w, 'a': P(a), 'b': P(path[m])}); k = m
    return out

def sample(it, step=0.05):
    if it.get('point'):   # a pad terminal: any point of the pad copper may start the track
        for p in G['pads']:
            bb = p['bb']
            if p['n'] == it['n'] and it['l'] in p['layers'] and bb[0] - 0.05 <= it['a'][0] <= bb[2] + 0.05 and bb[1] - 0.05 <= it['a'][1] <= bb[3] + 0.05:
                return [[round(x * 0.1, 1), round(y * 0.1, 1), it['l']] for x in range(math.ceil((bb[0] + 0.15) * 10), math.floor((bb[2] - 0.15) * 10) + 1) for y in range(math.ceil((bb[1] + 0.15) * 10), math.floor((bb[3] - 0.15) * 10) + 1)]
    n = max(1, int(round(math.dist(it['a'], it['b']) / step))); return [lerp(it['a'], it['b'], k / n) + [it['l']] for k in range(n + 1)]
hit = {}
for n_, t in enumerate(G['tracks']):
    if t['n'] in ('M12_OUT', 'GND') or t['l'] not in LAY: continue
    if any(i['l'] == t['l'] and seg_seg(t['a'], t['b'], i['a'], i['b']) < i['w'] / 2 + CLR + t['w'] / 2 - 1e-6 for i in TR) or any(pt_seg(v, t['a'], t['b']) < VR + CLR + t['w'] / 2 - 1e-6 for v in TV): hit.setdefault(t['n'], []).append(n_); t['hit'] = True
plans = []
for net in sorted(hit, key=lambda n: (ORDER.index(n) if n in ORDER else len(ORDER), n)):
  for LYR in LAY:
    idxs = [n_ for n_, t in enumerate(G['tracks']) if t['n'] == net and t['l'] == LYR]
    its = [G['tracks'][n_] for n_ in idxs]
    for comp in comps(its):
          if not any(its[c].get('hit') for c in comp): continue
          chain = [its[c] for c in comp]; w = min(t['w'] for t in chain)
          keep, deleted = [], []
          for t in chain:
              n = max(1, int(round(math.dist(t['a'], t['b']) / 0.05))); pts = [lerp(t['a'], t['b'], k / n) for k in range(n + 1)]; ok = [not inside_env(p, t['l'], t['w']) for p in pts]
              if all(ok): keep.append(dict(t, orig=True)); continue
              deleted.append({'l': t['l'], 'w': t['w'], 'a': t['a'], 'b': t['b']}); k = 0
              while k <= n:
                  if not ok[k]: k += 1; continue
                  m = k
                  while m < n and ok[m + 1]: m += 1
                  if m > k and math.dist(pts[k], pts[m]) >= 0.2: keep.append({'n': net, 'l': t['l'], 'w': t['w'], 'a': [round(v, 3) for v in pts[k]], 'b': [round(v, 3) for v in pts[m]], 'orig': False})
                  k = m + 1
          for d in list(deleted):   # a pad or via that lost its whole track stays a terminal
              for q in (d['a'], d['b']):
                  pt = {'n': net, 'l': d['l'], 'w': d['w'], 'a': q, 'b': q, 'orig': False, 'point': True}
                  if anchored(net, pt) and not any(touch(pt, k_) for k_ in keep) and not inside_env(q, d['l'], 0.0): keep.append(pt)
          cs = comps(keep); anc = [c for c in cs if any(anchored(net, keep[i]) for i in c)]; drop = [c for c in cs if c not in anc]
          for c in drop:
              for i in c:
                  if keep[i]['orig']: deleted.append({'l': keep[i]['l'], 'w': keep[i]['w'], 'a': keep[i]['a'], 'b': keep[i]['b']})
          redraw = [keep[i] for c in anc for i in c if not keep[i]['orig'] and not keep[i].get('point')]
          saved = round(sum(math.dist(t['a'], t['b']) for t in chain), 3)
          G['tracks'] = [t for t in G['tracks'] if not (t['n'] == net and t['l'] == LYR and any(t['a'] == d['a'] and t['b'] == d['b'] for d in deleted))] + [dict(t) for t in redraw]
          new, failed = [], []
          if len(anc) >= 2:
              xs_ = [q[0] for d in deleted for q in (d['a'], d['b'])]; ys_ = [q[1] for d in deleted for q in (d['a'], d['b'])]
              win = [math.floor(min(xs_)) - PAD, math.floor(min(ys_)) - PAD, math.ceil(max(xs_)) + PAD, math.ceil(max(ys_)) + PAD]
              done = [anc[0]]; todo = anc[1:]; pool = [q for i in anc[0] for q in sample(keep[i])]
              while todo:
                  goals = {n_: [q for i in c for q in sample(keep[i])] for n_, c in enumerate(todo)}
                  path = search(net, w, win, pool, [q for g_ in goals.values() for q in g_])
                  if path is None: failed = [[keep[i]['a'] for i in c][0] for c in todo]; break
                  endp = [p for p in path if p['k'] == 't'][-1]['b']
                  k_ = min(goals, key=lambda n_: min(math.dist(endp, q[:2]) for q in goals[n_]))
                  pool += goals[k_] + [q for p in path if p['k'] == 't' for q in sample(p, 0.1)]; todo.pop(k_)
                  for p in path:
                      new.append(dict(p, n=net))
                      if p['k'] == 't': G['tracks'].append({'n': net, 'l': p['l'], 'w': p['w'], 'a': p['a'], 'b': p['b']})
                      else: G['vias'].append({'n': net, 'at': p['at'], 'd': 0.8, 'drill': 0.3})
          kept_len = sum(math.dist(t['a'], t['b']) for c in anc for t in [keep[i] for i in c]); new_len = sum(math.dist(p['a'], p['b']) for p in new if p['k'] == 't')
          plans.append({'net': net, 'layer': LYR, 'chain_segments': len(chain), 'saved_chain_length_mm': saved, 'new_chain_length_mm': round(kept_len + new_len, 3), 'growth_mm': round(kept_len + new_len - saved, 3),
                        'new_vias': sum(p['k'] == 'v' for p in new), 'pieces_to_join': len(anc), 'failed_to_reach': failed, 'delete': deleted,
                        'redraw': [{'l': t['l'], 'w': t['w'], 'a': t['a'], 'b': t['b']} for t in redraw], 'hop': new})
          print(net, LYR, 'chain', len(chain), 'saved', saved, 'growth', plans[-1]['growth_mm'], 'vias', plans[-1]['new_vias'], 'pieces', len(anc), 'FAILED' if failed else 'ok', flush=True)
json.dump({'trunk': TJ['items'], 'plans': plans}, open(sys.argv[3], 'w'), indent=1)
