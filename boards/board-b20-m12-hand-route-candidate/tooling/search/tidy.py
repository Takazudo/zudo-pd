"""Turn the hop search output into clean per-net edits without dangling ends. usage: tidy.py geom.json hops.json plan.json

Per touched net: take its copper after the hops, split tracks where another track of the net joins them, strip every
tail that ends on neither a via nor a pad of the net, then list what differs from the delivered board."""
import json, math, sys
G = json.load(open(sys.argv[1])); H = json.load(open(sys.argv[2]))
def pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)); return math.dist(p, (a[0] + t * dx, a[1] + t * dy)), t
K = lambda t: (t['l'], round(t['w'], 3), tuple(round(v, 3) for v in t['a']), tuple(round(v, 3) for v in t['b']))
same = lambda x, y: K(x) == K(y) or K(x) == (y['l'], round(y['w'], 3), tuple(round(v, 3) for v in y['b']), tuple(round(v, 3) for v in y['a']))
out = []
for net in sorted({p['net'] for p in H['plans']}):
    pls = [p for p in H['plans'] if p['net'] == net]
    orig = [{'l': t['l'], 'w': t['w'], 'a': t['a'], 'b': t['b']} for t in G['tracks'] if t['n'] == net]
    dels = [d for p in pls for d in p['delete']]
    cur = [t for t in orig if not any(same(t, d) for d in dels)] + [dict(d) for p in pls for d in p['redraw']] + [{'l': h['l'], 'w': h['w'], 'a': h['a'], 'b': h['b']} for p in pls for h in p['hop'] if h['k'] == 't']
    cur = [t for t in cur if math.dist(t['a'], t['b']) > 1e-6]
    vias = [v['at'] for v in G['vias'] if v['n'] == net]; newv = [h['at'] for p in pls for h in p['hop'] if h['k'] == 'v']
    pads = [p for p in G['pads'] if p['n'] == net]
    # split at T joins
    changed = True
    while changed:
        changed = False
        for i, t in enumerate(cur):
            for u in cur + [{'l': t['l'], 'a': v, 'b': v} for v in newv]:   # a new via on a track body is a join too
                if u is t or u['l'] != t['l']: continue
                for q in (u['a'], u['b']):
                    d, tt = pt_seg(q, t['a'], t['b']); L = math.dist(t['a'], t['b'])
                    if d <= 0.11 and tt * L > 0.02 and (1 - tt) * L > 0.02:
                        m = [round(t['a'][0] + (t['b'][0] - t['a'][0]) * tt, 3), round(t['a'][1] + (t['b'][1] - t['a'][1]) * tt, 3)]
                        cur[i:i + 1] = [dict(t, b=m), dict(t, a=m)]; changed = True; break
                if changed: break
            if changed: break
    def anchor(q, l):
        if any(math.dist(q, v) <= 0.45 for v in vias + newv): return True
        return any((l in p['layers'] or p['drill'] > 0) and p['bb'][0] - 0.05 <= q[0] <= p['bb'][2] + 0.05 and p['bb'][1] - 0.05 <= q[1] <= p['bb'][3] + 0.05 for p in pads)
    sus0 = []
    again = True
    while again:
        again = False
        sus = sus0 + [(q, d['l']) for d in dels for q in (d['a'], d['b'])] + [(q, d['l']) for p in pls for d in p['redraw'] for q in (d['a'], d['b'])]   # only ends made by this plan can be tails
        stripped = True
        while stripped:
            stripped = False
            for t in list(cur):
                for q in (t['a'], t['b']):
                    if anchor(q, t['l']) or not any(l == t['l'] and math.dist(q, s_) <= 0.11 for s_, l in sus): continue
                    if not any(u is not t and u['l'] == t['l'] and pt_seg(q, u['a'], u['b'])[0] <= 0.11 for u in cur):
                        cur.remove(t); sus += [(t['a'], t['l']), (t['b'], t['l'])]; stripped = True; break
        for v in list(newv):   # a new via must join two layers
            if len({t['l'] for t in cur for q in (t['a'], t['b']) if math.dist(q, v) <= 0.45}) < 2:
                newv.remove(v); sus0 += [(q, t['l']) for t in cur for q in (t['a'], t['b']) if math.dist(q, v) <= 0.45]; again = True
    for t in list(cur):   # slivers left beyond a join at a cut end
        if math.dist(t['a'], t['b']) < 0.12 and any(not anchor(q, t['l']) and not any(u is not t and u['l'] == t['l'] and min(math.dist(q, u['a']), math.dist(q, u['b'])) <= 0.02 for u in cur) for q in (t['a'], t['b'])):
            cur.remove(t)
    usedv = [v for v in newv if any(math.dist(v, q) <= 0.45 for t in cur for q in (t['a'], t['b']))]
    for o in orig:   # an original that was only split at a join is left alone
        if any(same(o, c) for c in cur): continue
        on = [c for c in cur if c['l'] == o['l'] and abs(c['w'] - o['w']) < 1e-6 and pt_seg(c['a'], o['a'], o['b'])[0] < 0.002 and pt_seg(c['b'], o['a'], o['b'])[0] < 0.002]
        if on and abs(sum(math.dist(c['a'], c['b']) for c in on) - math.dist(o['a'], o['b'])) < 0.005:
            for c in on: cur.remove(c)
            cur.append(dict(o))
    oldv = [v for v in vias if len({t['l'] for t in orig for q in (t['a'], t['b']) if math.dist(q, v) <= 0.45}) >= 2 and len({t['l'] for t in cur for q in (t['a'], t['b']) if math.dist(q, v) <= 0.45}) < 2
            and not any(p['bb'][0] <= v[0] <= p['bb'][2] and p['bb'][1] <= v[1] <= p['bb'][3] for p in pads)]
    delete = [t for t in orig if not any(same(t, c) for c in cur)]; draw = [t for t in cur if not any(same(t, o) for o in orig)]
    lo = sum(math.dist(t['a'], t['b']) for t in orig); ln = sum(math.dist(t['a'], t['b']) for t in cur)
    out.append({'net': net, 'track_length_before_mm': round(lo, 2), 'track_length_after_mm': round(ln, 2), 'added_mm': round(ln - lo, 2), 'new_vias': usedv, 'delete_vias': oldv, 'delete': delete, 'draw': draw})
    print(net, round(lo, 2), '->', round(ln, 2), 'vias', len(usedv), 'delete', len(delete), 'draw', len(draw))
json.dump({'trunk': H['trunk'], 'nets': out}, open(sys.argv[3], 'w'), indent=1)
