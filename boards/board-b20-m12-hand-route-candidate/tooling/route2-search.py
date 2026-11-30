"""Route the new output branches to the moved J6 / J7, the +12 V branch first. usage: route2.py geom.json plan.json out.json

Grid A* (0.1 mm, octilinear) on the copper layers named per job, clearance 0.20 mm plus a 0.05 mm margin. The +12 V
job may displace thin tracks of other nets ("rip": whole chains between their vias, pads or junctions); each displaced
chain is then routed again between its two ends before the remaining branches. Layer changes of a job with
`via_group` use two vias 1.0 mm apart joined by a bar on both layers. Deterministic: fixed order and tie-breaking.
"""
import heapq, json, math, sys
import numpy as np
g = json.load(open(sys.argv[1])); plan = json.load(open(sys.argv[2]))
X0, Y0, X1, Y1 = plan['region']; S = 0.1
NX, NY = int(round((X1 - X0) / S)) + 1, int(round((Y1 - Y0) / S)) + 1
xs = X0 + S * np.arange(NX); ys = Y0 + S * np.arange(NY)
CLR, MARGIN, EDGE, VIA_R, PAIR = 0.2, 0.05, 0.3, 0.4, 10
LAYERS = ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu']
moved = {m['ref']: m for m in plan['moved']}
routed, ripped, report = [], [], []

def window(x0, y0, x1, y1):
    return max(0, int((x0 - X0) / S) - 1), min(NX, int((x1 - X0) / S) + 3), max(0, int((y0 - Y0) / S) - 1), min(NY, int((y1 - Y0) / S) + 3)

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
            if m: c = m['pads'][p['num']]; b = [c[0] - 1.0, c[1] - 1.0, c[0] + 1.0, c[1] + 1.0]
            yield f['ref'], p, b, c

KEEP_BOXES = plan.get('keep_boxes', [])   # tracks of a net with both ends inside a box stay fixed ("net", [x0, y0, x1, y1])

def is_soft(t, soft_w, keep):
    if any(t['net'] == n and all(bx[0] <= q[0] <= bx[2] and bx[1] <= q[1] <= bx[3] for q in (t['a'], t['b'])) for n, bx in KEEP_BOXES): return False
    return soft_w and t['w'] <= soft_w + 1e-9 and t['net'] != 'GND' and t['net'] not in keep

queue = [dict(j, _id=n) for n, j in enumerate(plan['jobs'])]

def obstacles(net, halfw, soft_w=0, keep=()):
    hard = {l: np.zeros((NX, NY), bool) for l in LAYERS}; soft = {l: np.zeros((NX, NY), bool) for l in LAYERS}
    r = CLR + halfw + MARGIN
    for t in g['tracks']:
        if t['net'] != net: mark_seg((soft if is_soft(t, soft_w, keep) else hard)[t['l']], t['a'], t['b'], t['w'] / 2 + r)
    for v in g['vias']:
        if v['net'] != net:
            for l in LAYERS: mark_seg(hard[l], v['c'], v['c'], v['d'] / 2 + r)
    for ref, p, b, c in pads():
        if p['net'] == net and net: continue
        lays = LAYERS if p['drill'] > 0 else (['F.Cu'] if 'F' in p['layers'] else ['B.Cu'])
        for l in lays: mark_rect(hard[l], b[0], b[1], b[2], b[3], r + (0.05 if p['drill'] > 0 and not p['net'] else 0))
    for j in queue:   # ends of chains still waiting for their re-route stay reachable
        if j.get('tips') and j['net'] != net:
            for q in j['tips']: mark_seg(hard[j['goal_layers'][0]], q, q, j['w'] / 2 + r)
    for z in g['zones']:
        if not z['rule'] and z['net'] in ('GND', net): continue
        px = [q[0] for q in z['pts']]; py = [q[1] for q in z['pts']]
        for l in z['layers']: mark_rect(hard[l], min(px), min(py), max(px), max(py), r if not z['rule'] else halfw + MARGIN)
    for it in routed:
        if it['net'] == net: continue
        if it['k'] == 't': mark_seg(hard[it['l']], it['a'], it['b'], it['w'] / 2 + r)
        else:
            for l in LAYERS: mark_seg(hard[l], it['c'], it['c'], VIA_R + r)
    e = EDGE + halfw + MARGIN; ex0, ey0, ex1, ey1 = plan['outline']
    for l in LAYERS:
        o = hard[l]; o[xs < ex0 + e, :] = True; o[xs > ex1 - e, :] = True; o[:, ys < ey0 + e] = True; o[:, ys > ey1 - e] = True
    return hard, soft

def idx(pt): return int(round((pt[0] - X0) / S)), int(round((pt[1] - Y0) / S))
def pos(i, j): return [round(X0 + i * S, 4), round(Y0 + j * S, 4)]
PAIRS = [(PAIR, 0), (0, PAIR), (-PAIR, 0), (0, -PAIR)]

def astar(job):
    net, w, layers = job['net'], job['w'], job.get('layers', ['F.Cu', 'B.Cu'])
    soft_w, keep, soft_cost = job.get('rip_max_w', 0), set(job.get('rip_keep', [])), job.get('rip_cost', 0)
    group, max_changes, via_cost = job.get('via_group', False), job.get('max_changes', 99), job.get('via_cost', 300)
    th, ts = obstacles(net, w / 2, soft_w, keep); vh, vs = obstacles(net, VIA_R, soft_w, keep)
    for bx in job.get('avoid_boxes', []):   # keep-clear rectangles for this job on every layer (switching hot loops)
        for l in LAYERS: mark_rect(th[l], *bx, w / 2 + MARGIN); mark_rect(vh[l], *bx, VIA_R + MARGIN)
    via_hard = vh['F.Cu'] | vh['In1.Cu'] | vh['In2.Cu'] | vh['B.Cu']; via_soft = vs['F.Cu'] | vs['In1.Cu'] | vs['In2.Cu'] | vs['B.Cu']
    gi, gj = idx(job['goal']); goal_layers = job.get('goal_layers', layers)
    own = {idx(v['c']) for v in g['vias'] if v['net'] == net} | {idx(it['c']) for it in routed if it['net'] == net and it['k'] == 'v'}
    near_own = np.zeros((NX, NY), bool)
    for v in [v['c'] for v in g['vias'] if v['net'] == net] + [it['c'] for it in routed if it['net'] == net and it['k'] == 'v']:
        mark_seg(near_own, v, v, 2 * VIA_R + CLR)
    job['_own'] = own
    def pair_dir(i, j, l, l2):
        for di, dj in PAIRS:
            a, b = i + di, j + dj
            if not (0 <= a < NX and 0 <= b < NY) or via_hard[a, b]: continue
            cells = [(i + di * k // PAIR, j + dj * k // PAIR) for k in range(PAIR + 1)]
            if any(th[l][c] or th[l2][c] for c in cells): continue
            return (di, dj), sum(1 for c in cells if ts[l][c] or ts[l2][c]) + int(via_soft[a, b])
        return None, 0
    MOV = [(1, 0, 10), (-1, 0, 10), (0, 1, 10), (0, -1, 10), (1, 1, 14), (1, -1, 14), (-1, 1, 14), (-1, -1, 14)]
    pq, best, prev = [], {}, {}
    for s in job['sources']:
        i, j = idx(s[:2])
        for l in (s[2:] or layers):
            if l in layers and not th[l][i, j]: st = (i, j, l, 0); best[st] = 0; heapq.heappush(pq, (0, 0, st))
    assert pq, f'{net}: every source point is blocked'
    assert not all(th[l][gi, gj] for l in goal_layers), f'{net}: goal blocked'
    h = lambda i, j: 10 * max(abs(i - gi), abs(j - gj)) + 4 * min(abs(i - gi), abs(j - gj))
    pops = 0
    while pq:
        f, c, st = heapq.heappop(pq)
        if c > best.get(st, 1e18): continue
        pops += 1
        if job.get('reroute_of') and pops > plan.get('reroute_node_cap', 10 ** 12): return None, None   # search budget for one displaced chain
        i, j, l, n = st
        if (i, j) == (gi, gj) and l in goal_layers:
            path = [st]
            while st in prev: st = prev[st]; path.append(st)
            return path[::-1], pair_dir if group else None
        d0 = prev.get(st); pd = None if d0 is None else (i - d0[0], j - d0[1])
        for di, dj, cost in MOV:
            a, b = i + di, j + dj
            if not (0 <= a < NX and 0 <= b < NY) or th[l][a, b]: continue
            if di and dj and (th[l][a, j] or th[l][i, b]): continue
            nc = c + cost + (soft_cost * cost // 10 if ts[l][a, b] else 0) + (0 if pd in (None, (di, dj), (0, 0)) else 3)
            ns = (a, b, l, n)
            if nc < best.get(ns, 1e18): best[ns] = nc; prev[ns] = st; heapq.heappush(pq, (nc + h(a, b), nc, ns))
        if (i, j) in own and not group:   # an existing via of this net: change layer there without a new via
            for l2 in layers:
                ns = (i, j, l2, n)
                if l2 != l and not th[l2][i, j] and c + 1 < best.get(ns, 1e18): best[ns] = c + 1; prev[ns] = st; heapq.heappush(pq, (c + 1 + h(i, j), c + 1, ns))
        elif n < max_changes and not via_hard[i, j] and not near_own[i, j]:
            for l2 in layers:
                if l2 == l or th[l2][i, j]: continue
                extra = soft_cost * 8 if via_soft[i, j] else 0
                if group:
                    d, softs = pair_dir(i, j, l, l2)
                    if d is None: continue
                    extra += soft_cost * softs
                ns = (i, j, l2, n + 1); nc = c + via_cost + extra
                if nc < best.get(ns, 1e18): best[ns] = nc; prev[ns] = st; heapq.heappush(pq, (nc + h(i, j), nc, ns))
    return None, None

def to_items(job, path, pair_dir):
    net, w, items, k = job['net'], job['w'], [], 0
    while k < len(path) - 1:
        a, b = path[k], path[k + 1]
        if a[2] != b[2]:
            if (a[0], a[1]) in job['_own'] and not pair_dir: k += 1; continue
            items.append({'net': net, 'k': 'v', 'c': pos(a[0], a[1])})
            if pair_dir:
                (di, dj), _ = pair_dir(a[0], a[1], a[2], b[2]); q = pos(a[0] + di, a[1] + dj)
                items.append({'net': net, 'k': 'v', 'c': q})
                for l in (a[2], b[2]): items.append({'net': net, 'k': 't', 'l': l, 'w': w, 'a': pos(a[0], a[1]), 'b': q, 'bar': True})
            k += 1; continue
        d = (b[0] - a[0], b[1] - a[1]); m = k + 1
        while m < len(path) - 1 and path[m + 1][2] == a[2] and (path[m + 1][0] - path[m][0], path[m + 1][1] - path[m][1]) == d: m += 1
        items.append({'net': net, 'k': 't', 'l': a[2], 'w': w, 'a': pos(a[0], a[1]), 'b': pos(path[m][0], path[m][1])}); k = m
    return items

def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))

def seg_seg(a, b, c, d):
    def ccw(p, q, r): return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if a != b and c != d and ccw(a, b, c) * ccw(a, b, d) < 0 and ccw(c, d, a) * ccw(c, d, b) < 0: return 0.0
    return min(seg_dist(a, c, d), seg_dist(b, c, d), seg_dist(c, a, b), seg_dist(d, a, b))

def rip_for(job, items):
    """thin other-net tracks nearer than the clearance to the new items, widened to whole chains; returns reroute jobs"""
    soft_w, keep = job.get('rip_max_w', 0), set(job.get('rip_keep', []))
    hit = set()
    for n, t in enumerate(g['tracks']):
        if t['net'] == job['net'] or not is_soft(t, soft_w, keep): continue
        for it in items:
            if it['k'] == 't':
                if it['l'] == t['l'] and seg_seg(t['a'], t['b'], it['a'], it['b']) < t['w'] / 2 + it['w'] / 2 + CLR + MARGIN - 1e-6: hit.add(n); break
            elif seg_dist(it['c'], t['a'], t['b']) < t['w'] / 2 + VIA_R + CLR + MARGIN - 1e-6: hit.add(n); break
    key = lambda p: (round(p[0], 3), round(p[1], 3))
    def anchors(net):
        pts = {key(v['c']) for v in g['vias'] if v['net'] == net}
        for ref, p, b, c in pads():
            if p['net'] == net: pts.add(('pad', ref, p['num']))
        return pts
    def at_pad(net, layer, pt):
        for ref, p, b, c in pads():
            if p['net'] == net and b[0] - 1e-6 <= pt[0] <= b[2] + 1e-6 and b[1] - 1e-6 <= pt[1] <= b[3] + 1e-6 and (p['drill'] > 0 or layer[0] in p['layers']): return True
        return False
    jobs, done = [], set()
    for n in sorted(hit):
        if n in done: continue
        t = g['tracks'][n]; net, layer = t['net'], t['l']
        same = [m for m, u in enumerate(g['tracks']) if u['net'] == net and u['l'] == layer]
        ends = {}
        for m in same:
            for e in ('a', 'b'): ends.setdefault(key(g['tracks'][m][e]), []).append(m)
        vias = {key(v['c']) for v in g['vias'] if v['net'] == net}
        chain = [n]; tips = []
        for e in ('a', 'b'):
            cur, pt = n, g['tracks'][n][e]
            while True:
                k = key(pt); others = [m for m in ends[k] if m != cur]
                if k in vias or at_pad(net, layer, pt) or len(others) != 1 or others[0] in chain: break
                cur = others[0]; chain.append(cur); u = g['tracks'][cur]; pt = u['b'] if key(u['a']) == k else u['a']
            tips.append(list(pt))
        done.update(chain)
        for m in chain: ripped.append({'net': net, 'l': layer, 'a': g['tracks'][m]['a'], 'b': g['tracks'][m]['b'], 'w': g['tracks'][m]['w']})
        jobs.append({'net': net, 'w': t['w'], 'sources': [tips[0] + [layer]], 'goal': tips[1], 'goal_layers': [layer], 'layers': ['F.Cu', 'In2.Cu', 'B.Cu'],
                     'via_cost': job.get('reroute_via_cost', {}).get(net, 150), 'reroute_of': f"{net} {layer} chain of {len(chain)}", 'tips': tips,
                     'old_length_mm': round(sum(math.dist(g['tracks'][m]['a'], g['tracks'][m]['b']) for m in chain), 3)})
        if job.get('reroute_avoid_boxes'):   # displaced chains keep out of the same rectangles, unless a chain end lies inside one
            inside = lambda q, bx: bx[0] - 0.3 <= q[0] <= bx[2] + 0.3 and bx[1] - 0.3 <= q[1] <= bx[3] + 0.3
            jobs[-1]['avoid_boxes'] = [bx for bx in job['reroute_avoid_boxes'] if not any(inside(q, bx) for q in tips)]
            jobs[-1]['ends_inside_a_box'] = len(jobs[-1]['avoid_boxes']) != len(job['reroute_avoid_boxes'])
    g['tracks'] = [u for m, u in enumerate(g['tracks']) if m not in done]
    first = job.get('reroute_first', [])   # chains with a length limit are re-routed before the others
    jobs.sort(key=lambda j: first.index(j['net']) if j['net'] in first else len(first))
    if job.get('reroute_shortest_first'): jobs.sort(key=lambda j: (j['net'] not in first, j['old_length_mm']))
    return jobs

while queue:
    job = queue.pop(0)
    job.setdefault('sources', [])
    for seg in job.get('source_tracks', []):
        hit = [t for t in g['tracks'] if t['net'] == job['net'] and t['l'] == seg['l'] and t['w'] >= seg['min_w']
               and all(seg['box'][0] <= q[0] <= seg['box'][2] and seg['box'][1] <= q[1] <= seg['box'][3] for q in (t['a'], t['b']))]
        assert hit, seg
        for t in hit:
            n = max(1, int(math.dist(t['a'], t['b']) / 0.5))
            for k in range(n + 1): job['sources'].append([t['a'][0] + (t['b'][0] - t['a'][0]) * k / n, t['a'][1] + (t['b'][1] - t['a'][1]) * k / n, seg['l']])
    try: path, pair_dir = astar(job)
    except AssertionError as err:   # a blocked end is a failed chain, not a failed run
        print('BLOCKED', err, job.get('reroute_of'), job.get('tips'), flush=True); path, pair_dir = None, None
    if not path:
        print('NO ROUTE', job['net'], job.get('reroute_of', ''), flush=True); report.append({'net': job['net'], 'failed': True, 'reroute_of': job.get('reroute_of'), 'tips': job.get('tips'), 'old_length_mm': job.get('old_length_mm')}); continue
    items = to_items(job, path, pair_dir)
    for it in items: it['job'] = job.get('_id'); it['chain'] = job.get('reroute_of')
    if job.get('probe'):   # diagnostic only: print the corners and what would be displaced, then stop
        cs = [path[0]] + [b for a, b, c in zip(path, path[1:], path[2:]) if (b[0] - a[0], b[1] - a[1], b[2]) != (c[0] - b[0], c[1] - b[1], c[2])] + [path[-1]]
        print('PROBE', job['w'], round(sum(math.dist(i['a'], i['b']) for i in items if i['k'] == 't'), 1), [(pos(c[0], c[1]), c[2]) for c in cs],
              [j['reroute_of'] for j in rip_for(job, items)] if job.get('rip_max_w') else [], flush=True); sys.exit(0)
    if job.get('rip_max_w'): queue = rip_for(job, items) + queue
    routed += items
    segs = [i for i in items if i['k'] == 't' and not i.get('bar')]
    report.append({'net': job['net'], 'reroute_of': job.get('reroute_of'), 'old_length_mm': job.get('old_length_mm'), 'tips': job.get('tips'),
                   'ends_inside_a_box': job.get('ends_inside_a_box'), 'width': job['w'], 'length_mm': round(sum(math.dist(i['a'], i['b']) for i in segs), 3),
                   'layer_changes': sum(1 for a, b in zip(path, path[1:]) if a[2] != b[2]) if job.get('via_group') else sum(i['k'] == 'v' for i in items), 'vias': sum(i['k'] == 'v' for i in items),
                   'by_layer': {l: round(sum(math.dist(i['a'], i['b']) for i in segs if i['l'] == l), 3) for l in ('F.Cu', 'In2.Cu', 'B.Cu')}})
    print(report[-1], flush=True)
    if plan.get('dump_each'): json.dump({'items': routed, 'report': report, 'ripped': ripped}, open(sys.argv[3] + '.partial', 'w'))
for jn, job in enumerate(plan['jobs']):   # widen a finished trunk segment by segment where the wider copper keeps every clearance and displaces nothing
    if not job.get('widen_to'): continue
    wide = job['widen_to']; free, _ = obstacles(job['net'], wide / 2)
    for it in routed:
        if it['net'] != job['net'] or it['k'] != 't' or it.get('bar') or it['w'] != job['w'] or it.get('job') != jn: continue
        n = max(1, int(math.dist(it['a'], it['b']) / 0.05))
        pts = [idx([it['a'][0] + (it['b'][0] - it['a'][0]) * k / n, it['a'][1] + (it['b'][1] - it['a'][1]) * k / n]) for k in range(n + 1)]
        if not any(free[it['l']][c] for c in pts): it['w'] = wide
for it in routed: it.pop('job', None)
n_route = len(routed)
routed += plan.get('extra_items', [])
json.dump({'items': routed, 'route_item_count': n_route, 'ripped': ripped, 'report': report, 'removed_gnd_vias': []}, open(sys.argv[3], 'w'), indent=1)
