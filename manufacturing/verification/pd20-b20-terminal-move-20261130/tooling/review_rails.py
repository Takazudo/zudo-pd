"""Whole-path review of the three output rails on report inputs (host, stdlib; uses current-check.py's graph, widest path and IPC-2221 functions unchanged).

usage: review_rails.py GEOM ROUTES OUT.json     (run from the repository root)
current-check.py rates only the narrowest segment of each widest path. This lists every segment class on the path from
the FET to each connector pin, so that an inner-layer section or a single via that is not the narrowest width is seen.
CALCULATED from nominal copper; not measured.
"""
import hashlib, heapq, importlib.util, json, math, sys
from pathlib import Path
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / 'scripts/pcb/board-b20'))
argv = sys.argv; sys.argv = argv[:1]
s = importlib.util.spec_from_file_location('cc', ROOT / 'scripts/pcb/board-b20/current-check.py'); cc = importlib.util.module_from_spec(s); s.loader.exec_module(cc)
geom, routes = json.load(open(argv[1])), json.load(open(argv[2]))
RHO, VIA_MOHM = 1.72e-8, 1.17
PATHS = [('+12', 'P12_OUT', 'Q2.9', 'J7.2'), ('+12', 'P12_OUT', 'Q2.9', 'J10.9'), ('+5', 'P5_OUT', 'Q4.9', 'J7.1'), ('+5', 'P5_OUT', 'Q4.9', 'J10.11'),
         ('-12', 'M12_OUT', 'Q6.9', 'J6.2'), ('-12', 'M12_OUT', 'Q6.9', 'J10.1')]


def walk(adj, src, dst):
    best, prev, pq, k = {src: 99.0}, {}, [(-99.0, 0, src)], 0
    while pq:
        w, _, u = heapq.heappop(pq); w = -w
        if u == dst: break
        if w < best.get(u, -1): continue
        for v, ww, info in adj.get(u, []):
            nw = min(w, ww)
            if nw > best.get(v, -1):
                best[v], prev[v] = nw, (u, info); k += 1; heapq.heappush(pq, (-nw, k, v))
    segs, u = [], dst
    while u in prev:
        u, info = prev[u]; segs.append(info)
    return segs[::-1] if dst in best else None


rows = []
for rail, net, a, b in PATHS:
    adj = cc.graph(net, geom, routes)
    segs = walk(adj, ('p', *a.split('.')), ('p', *b.split('.')))
    amps = {case: cc.CASES[case]['loads'][rail] for case in cc.CONTRACT_CASES}
    row = {'rail': rail, 'net': net, 'from': a, 'to': b, 'current_a': amps}
    if segs is None:
        row['status'] = 'NOT CONNECTED BY TRACKS'; rows.append(row); continue
    classes, r_mohm = {}, 0.0
    for sg in segs:
        if sg[0] in ('via', 'pad'): continue
        c = classes.setdefault((sg[0], sg[1]), 0.0); classes[(sg[0], sg[1])] = c + sg[2]
        r_mohm += RHO * sg[2] * 1e-3 / (sg[1] * 1e-3 * cc.CU_MM[sg[0]] * 1e-3) * 1e3
    via_at = sorted({sg[3] for sg in segs if sg[0] == 'via'})
    groups = [{'at': list(c), 'vias': sum(1 for v in routes['vias'] if v['net'] == net and math.dist(v['at'], c) <= cc.TWIN_R)} for c in via_at]
    r_mohm += sum(VIA_MOHM / g['vias'] for g in groups)
    row.update({
        'path_length_mm': round(sum(classes.values()), 2),
        'segments': [{'layer': l, 'width_mm': w, 'length_mm': round(n, 2), 'copper_mm': cc.CU_MM[l],
                      'ipc2221_rise_k': {case: round(cc.rise(i, w, l), 1) for case, i in amps.items()}} for (l, w), n in sorted(classes.items())],
        'via_groups': [dict(g, ipc2221_rise_k={case: round(cc.via_rise(i / g['vias']), 1) for case, i in amps.items()}) for g in groups],
        'resistance_mohm_calculated': round(r_mohm, 1), 'drop_mV_at_continuous': round(r_mohm * amps['continuous'], 1),
        'worst_segment_rise_k_continuous': max(cc.rise(amps['continuous'], w, l) for (l, w) in classes).__round__(1),
        'inner_layer_length_mm': round(sum(n for (l, w), n in classes.items() if l == 'In2'), 2),
        'single_via_layer_changes': sum(g['vias'] == 1 for g in groups)})
    rows.append(row)
json.dump({'schema_version': 1, 'status': 'CALCULATED, NOT MEASURED. Whole-path view; the load is taken through the single widest path, parallel copper is not credited.',
           'inputs_sha256': {a: hashlib.sha256(open(a, 'rb').read()).hexdigest() for a in argv[1:3]},
           'basis': 'rho 1.72e-8 ohm m, copper thickness and IPC-2221 constants of current-check.py, 1.17 mohm per 0.3 mm via barrel', 'paths': rows},
          open(argv[3], 'w'), indent=1)
for r in rows:
    print(r['rail'], r['from'], r['to'], r.get('path_length_mm'), r.get('resistance_mohm_calculated'), r.get('drop_mV_at_continuous'), r.get('worst_segment_rise_k_continuous'),
          r.get('inner_layer_length_mm'), [g['vias'] for g in r.get('via_groups', [])])
