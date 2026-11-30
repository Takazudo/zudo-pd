"""Route the three new output trunks to the moved J6 / J7. usage: route_t.py geom.json plan.json out.json

Grid A* (0.1 mm, octilinear) on F.Cu and B.Cu with through vias. Every other-net copper item, hole, rule area and
non-GND zone is an obstacle inflated by the 0.20 mm clearance, half the trunk width and a 0.05 mm margin; the GND
pours are not obstacles (they refill). Deterministic: no randomness, fixed tie-breaking.
"""
import heapq, json, math, sys
import numpy as np
g = json.load(open(sys.argv[1])); plan = json.load(open(sys.argv[2]))
X0, Y0, X1, Y1 = plan['region']; S = 0.1
NX, NY = int(round((X1 - X0) / S)) + 1, int(round((Y1 - Y0) / S)) + 1
xs = X0 + S * np.arange(NX); ys = Y0 + S * np.arange(NY)
CLR, MARGIN, EDGE, VIA_R = 0.2, 0.05, 0.3, 0.4
LAYERS = ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu']
SOFT_GND = plan.get('soft_gnd_via_cost', 0)
moved = {m['ref']: m for m in plan['moved']}

def window(x0, y0, x1, y1):
    i0, i1 = max(0, int((x0 - X0) / S) - 1), min(NX, int((x1 - X0) / S) + 3)
    j0, j1 = max(0, int((y0 - Y0) / S) - 1), min(NY, int((y1 - Y0) / S) + 3)
    return i0, i1, j0, j1

def mark_seg(grid, a, b, r):
    i0, i1, j0, j1 = window(min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r)
    if i0 >= i1 or j0 >= j1: return
    gx, gy = np.meshgrid(xs[i0:i1], ys[j0:j1], indexing='ij')
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = np.zeros_like(gx) if L2 == 0 else np.clip(((gx - a[0]) * dx + (gy - a[1]) * dy) / L2, 0, 1)
    grid[i0:i1, j0:j1] |= (gx - a[0] - t * dx) ** 2 + (gy - a[1] - t * dy) ** 2 < r * r

def mark_rect(grid, x0, y0, x1, y1, r):
    i0, i1, j0, j1 = window(x0 - r, y0 - r, x1 + r, y1 + r)
    if i0 >= i1 or j0 >= j1: return
    gx, gy = np.meshgrid(xs[i0:i1], ys[j0:j1], indexing='ij')
    ddx = np.maximum(np.maximum(x0 - gx, gx - x1), 0); ddy = np.maximum(np.maximum(y0 - gy, gy - y1), 0)
    grid[i0:i1, j0:j1] |= ddx ** 2 + ddy ** 2 < r * r

def pads():
    for f in g['fps']:
        m = moved.get(f['ref'])
        for p in f['pads']:
            b, c = p['bbox'], p['c']
            if m:  # moved terminal: pad box re-centred on its new pad position (2.0 mm round pad)
                c = m['pads'][p['num']]; b = [c[0] - 1.0, c[1] - 1.0, c[0] + 1.0, c[1] + 1.0]
            yield f['ref'], p, b, c

def obstacles(net, halfw):
    """per-layer blocked grids for a track of half width halfw on `net`"""
    out = {l: np.zeros((NX, NY), bool) for l in LAYERS}
    r = CLR + halfw + MARGIN
    for t in g['tracks']:
        if t['net'] != net: mark_seg(out[t['l']], t['a'], t['b'], t['w'] / 2 + r)
    soft = np.zeros((NX, NY), bool)
    for v in g['vias']:
        if v['net'] != net:
            if v['net'] == 'GND' and SOFT_GND:
                mark_seg(soft, v['c'], v['c'], v['d'] / 2 + r); continue
            for l in LAYERS: mark_seg(out[l], v['c'], v['c'], v['d'] / 2 + r)
    out['soft'] = soft
    for ref, p, b, c in pads():
        if p['net'] == net and net: continue
        lays = LAYERS if p['drill'] > 0 else (['F.Cu'] if 'F' in p['layers'] else ['B.Cu'])
        rr = r + (0.05 if p['drill'] > 0 and not p['net'] else 0)   # NPTH: 0.25 mm hole clearance
        for l in lays: mark_rect(out[l], b[0], b[1], b[2], b[3], rr)
    for z in g['zones']:
        if not z['rule'] and z['net'] in ('GND', net): continue
        px = [q[0] for q in z['pts']]; py = [q[1] for q in z['pts']]
        for l in z['layers']:
            if l in out: mark_rect(out[l], min(px), min(py), max(px), max(py), r if not z['rule'] else halfw + MARGIN)
    for item in routed:
        if item['net'] == net: continue
        if item['k'] == 't': mark_seg(out[item['l']], item['a'], item['b'], item['w'] / 2 + r)
        else:
            for l in LAYERS: mark_seg(out[l], item['c'], item['c'], VIA_R + r)
    e = EDGE + halfw + MARGIN
    for l in LAYERS + ['soft']:
        o = out[l]; n = int(math.ceil(e / S))
        ex0, ey0, ex1, ey1 = plan['outline']
        o[xs < ex0 + e, :] = True; o[xs > ex1 - e, :] = True; o[:, ys < ey0 + e] = True; o[:, ys > ey1 - e] = True
    return out

def idx(pt): return int(round((pt[0] - X0) / S)), int(round((pt[1] - Y0) / S))

def astar(net, w, sources, goal, layers, via_cost, goal_layers):
    track = obstacles(net, w / 2); via = obstacles(net, VIA_R)
    via_ok = ~(via['F.Cu'] | via['In1.Cu'] | via['In2.Cu'] | via['B.Cu'] | via['soft'])
    soft = track['soft']
    gi, gj = idx(goal)
    MOV = [(1, 0, 10), (-1, 0, 10), (0, 1, 10), (0, -1, 10), (1, 1, 14), (1, -1, 14), (-1, 1, 14), (-1, -1, 14)]
    pq, best, prev = [], {}, {}
    for s in sources:
        i, j = idx(s[:2])
        for l in (s[2:] or layers):
            if l not in layers or track[l][i, j]: continue
            st = (i, j, l); best[st] = 0; heapq.heappush(pq, (0, 0, st))
    assert pq, f'{net}: every source point is blocked'
    assert not any(track[l][gi, gj] for l in goal_layers), f'{net}: goal blocked'
    h = lambda i, j: 10 * max(abs(i - gi), abs(j - gj)) + 4 * min(abs(i - gi), abs(j - gj))
    while pq:
        f, c, st = heapq.heappop(pq)
        if c > best.get(st, 1e18): continue
        i, j, l = st
        if (i, j) == (gi, gj) and l in goal_layers:
            path = [st]
            while st in prev: st = prev[st]; path.append(st)
            return path[::-1], c
        d0 = prev.get(st); pd = None if d0 is None else (i - d0[0], j - d0[1])
        for di, dj, cost in MOV:
            a, b = i + di, j + dj
            if not (0 <= a < NX and 0 <= b < NY) or track[l][a, b]: continue
            if di and dj and (track[l][a, j] or track[l][i, b]): continue
            nc = c + cost + (SOFT_GND if soft[a, b] and not soft[i, j] else 0) + (cost if soft[a, b] else 0) + (0 if pd in (None, (di, dj), (0, 0)) else 3) + plan.get('layer_cost', {}).get(l, 0) * cost // 10
            ns = (a, b, l)
            if nc < best.get(ns, 1e18): best[ns] = nc; prev[ns] = st; heapq.heappush(pq, (nc + h(a, b), nc, ns))
        if via_ok[i, j]:
            for l2 in layers:
                if l2 == l: continue
                ns = (i, j, l2); nc = c + via_cost
                if not track[l2][i, j] and nc < best.get(ns, 1e18): best[ns] = nc; prev[ns] = st; heapq.heappush(pq, (nc + h(i, j), nc, ns))
    DEBUG['explored'] = set(best); DEBUG['track'] = track; DEBUG['via_ok'] = via_ok
    return None, None

def to_items(net, w, path):
    items = []; k = 0
    while k < len(path) - 1:
        a = path[k]; b = path[k + 1]
        if a[2] != b[2]:
            items.append({'net': net, 'k': 'v', 'c': [round(X0 + a[0] * S, 4), round(Y0 + a[1] * S, 4)]}); k += 1; continue
        d = (b[0] - a[0], b[1] - a[1]); m = k + 1
        while m < len(path) - 1 and path[m + 1][2] == a[2] and (path[m + 1][0] - path[m][0], path[m + 1][1] - path[m][1]) == d: m += 1
        e = path[m]
        items.append({'net': net, 'k': 't', 'l': a[2], 'w': w, 'a': [round(X0 + a[0] * S, 4), round(Y0 + a[1] * S, 4)],
                      'b': [round(X0 + e[0] * S, 4), round(Y0 + e[1] * S, 4)]}); k = m
    return items

routed = []; report = []; DEBUG = {}; removed = []
for job in plan['jobs']:
    for seg in job.get('source_tracks', []):   # existing same-net copper: sample it every 0.5 mm
        hit = [t for t in g['tracks'] if t['net'] == job['net'] and t['l'] == seg['l'] and t['w'] >= seg['min_w']
               and all(seg['box'][0] <= q[0] <= seg['box'][2] and seg['box'][1] <= q[1] <= seg['box'][3] for q in (t['a'], t['b']))]
        assert hit, seg
        for t in hit:
            n = max(1, int(math.dist(t['a'], t['b']) / 0.5))
            for k in range(n + 1):
                job['sources'].append([t['a'][0] + (t['b'][0] - t['a'][0]) * k / n, t['a'][1] + (t['b'][1] - t['a'][1]) * k / n, seg['l']])
    path, cost = astar(job['net'], job['w'], job['sources'], job['goal'], job.get('layers', ['F.Cu', 'B.Cu']), job.get('via_cost', 300), job.get('goal_layers', ['F.Cu', 'B.Cu']))
    if not path:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        fig, axs = plt.subplots(1, 2, figsize=(22, 10))
        for ax, l in zip(axs, ('F.Cu', 'B.Cu')):
            img = DEBUG['track'][l].astype(float).T
            for (i, j, ll) in DEBUG['explored']:
                if ll == l: img[j, i] = 0.5
            ax.imshow(img, extent=[X0, X1, Y1, Y0], cmap='gray_r'); ax.set_title(l + ' ' + job['net']); ax.plot(*job['goal'], 'r*')
            ax.set_xticks(range(int(X0), int(X1) + 1, 2)); ax.set_yticks(range(int(Y0), int(Y1) + 1, 2)); ax.tick_params(labelsize=5); ax.grid(True, lw=0.2)
        fig.savefig('tmp/b20t/debug.png', dpi=90, bbox_inches='tight')
    assert path, f"NO ROUTE {job['net']} explored {len(DEBUG['explored'])}"
    items = to_items(job['net'], job['w'], path)
    if job.get('widen_to'):   # widen each whole segment whose centreline is also free at the wider width
        wide = obstacles(job['net'], job['widen_to'] / 2)
        out = []
        for it in items:
            if it['k'] != 't': out.append(it); continue
            n = max(1, int(round(math.dist(it['a'], it['b']) / S)))
            pt = lambda k: [round(it['a'][0] + (it['b'][0] - it['a'][0]) * k / n, 4), round(it['a'][1] + (it['b'][1] - it['a'][1]) * k / n, 4)]
            free = [not (wide[it['l']][idx(pt(k))] or wide['soft'][idx(pt(k))]) for k in range(n + 1)]
            k = 0
            while k < n:   # maximal runs; a wide run must be at least 2 mm long to be worth a width step
                m = k
                while m < n and free[m + 1] == free[k] and free[m] == free[k]: m += 1
                m = max(m, k + 1)
                w = job['widen_to'] if free[k] and all(free[k:m + 1]) and math.dist(pt(k), pt(m)) >= 2.0 else it['w']
                if out and out[-1]['k'] == 't' and out[-1]['l'] == it['l'] and out[-1]['w'] == w and out[-1]['b'] == pt(k) and out[-1].get('src') is it:
                    out[-1]['b'] = pt(m)
                else: out.append({'net': it['net'], 'k': 't', 'l': it['l'], 'w': w, 'a': pt(k), 'b': pt(m), 'src': it})
                k = m
        for it in out: it.pop('src', None)
        items = out
    routed += items
    for v in g['vias']:
        if v['net'] != 'GND': continue
        for it in items:
            if it['k'] == 't':
                a, b = it['a'], it['b']; dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
                t = 0 if L2 == 0 else max(0, min(1, ((v['c'][0] - a[0]) * dx + (v['c'][1] - a[1]) * dy) / L2))
                d = math.dist(v['c'], (a[0] + t * dx, a[1] + t * dy)) - it['w'] / 2
            else: d = math.dist(v['c'], it['c']) - VIA_R
            if d < v['d'] / 2 + CLR + MARGIN - 1e-6 and v['c'] not in removed: removed.append(v['c'])
    length = sum(math.dist(i['a'], i['b']) for i in items if i['k'] == 't')
    report.append({'net': job['net'], 'width': job['w'], 'length_mm': round(length, 3),
                   'by_width': {str(w): round(sum(math.dist(i['a'], i['b']) for i in items if i['k'] == 't' and i['w'] == w), 3) for w in sorted({i['w'] for i in items if i['k'] == 't'})}, 'vias': sum(i['k'] == 'v' for i in items),
                   'by_layer': {l: round(sum(math.dist(i['a'], i['b']) for i in items if i['k'] == 't' and i['l'] == l), 3) for l in ('F.Cu', 'B.Cu')}})
    print(report[-1], flush=True)
routed += plan.get('extra_items', [])
json.dump({'items': routed, 'report': report, 'removed_gnd_vias': removed}, open(sys.argv[3], 'w'), indent=1)
