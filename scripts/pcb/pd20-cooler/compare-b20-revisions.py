#!/usr/bin/env python3
"""Semantic change boundary between the pre-cooler B20 and a PD20-Cooler-A1 B20 (both natively refilled).

Pure Python (scripts/schgen/sexp.py). UUIDs are ignored; components, nets, outline,
stackup, setup, tracks, vias, zone definitions, board graphics and text are compared,
and the reviewed PD20-Cooler-A1 boundary is asserted, so an unrelated change fails:

- every footprint (including H1-H7) is unchanged and none is added or removed;
- every track segment and arc is unchanged; nets are unchanged;
- exactly the five contract GND stitching vias are removed and no via is added;
- the seven baseline zone definitions are retained and exactly four PD20_COOLER_H4..H7
  rule areas are added, each on all four copper layers;
- outline, graphics, text, setup, stackup and layer table are unchanged;
- every filled-copper vertex that changes (fracture slits removed first, per zone
  and layer) lies within FILL_REACH_MM of a cooler mount centre, or on the other
  revision's fill boundary within FILL_BOUNDARY_TOL_MM (re-simplification jitter).

Native refill stability alone does not prove this boundary; this comparison does.
"""
import argparse
import collections
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/schgen'))
sys.path.insert(0, str(ROOT / 'scripts/pcb/pd20-cooler'))
from sexp import atom, find_all, load  # noqa: E402
import b20_cooler as cooler  # noqa: E402

_spec = importlib.util.spec_from_file_location('verify_insert_parts', ROOT / 'scripts/pcb/board-b20/verify-insert-parts.py')
_vip = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_vip)

IGNORED = {'uuid', 'tstamp', 'filled_polygon', 'filled_areas_thickness'}
# Exclusion radius 3.5 mm plus 3.0 mm for the refilled pour boundary, thermal spokes and removed-via voids.
FILL_REACH_MM = 6.5
# Beyond that reach a changed vertex must lie on the other revision's fill boundary within this distance. KiCad's
# fill recomputation re-simplifies whole polygons, which moves or splits vertices by a few micrometres far from an edit.
FILL_BOUNDARY_TOL_MM = 0.01
GRID_MM = 2.0
# Named, reviewed fill consequences beyond the reach (contract reviewed_fill_changes); anything else still fails.
REVIEWED_FILL_CHANGES = cooler.CONTRACT.get('reviewed_fill_changes', [])


def _ring_index(rings):
    grid = collections.defaultdict(list)
    for ring in rings:
        for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
            for gx in range(int(math.floor(min(ax, bx) / GRID_MM)), int(math.floor(max(ax, bx) / GRID_MM)) + 1):
                for gy in range(int(math.floor(min(ay, by) / GRID_MM)), int(math.floor(max(ay, by) / GRID_MM)) + 1):
                    grid[(gx, gy)].append(((ax, ay), (bx, by)))
    return grid


def _boundary_distance(index, x, y):
    gx, gy = int(math.floor(x / GRID_MM)), int(math.floor(y / GRID_MM))
    best = math.inf
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for a, b in index.get((gx + dx, gy + dy), ()):
                best = min(best, _vip.seg_distance((x, y), a, b))
    return best


def _rel(path):
    path = Path(path).resolve()
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name


def strip(node):
    if not isinstance(node, list):
        return atom(node) if isinstance(node, tuple) else node
    if node and isinstance(node[0], tuple) and atom(node[0]) in IGNORED:
        return None
    return tuple(v for v in (strip(child) for child in node) if v is not None)


def tag(node):
    return atom(node[0]) if isinstance(node, list) and node else None


def top(tree, name):
    return collections.Counter(strip(n) for n in tree if tag(n) == name)


def footprints(tree):
    rows = {}
    for fp in find_all(tree, 'footprint'):
        ref = {atom(n[1]): atom(n[2]) for n in find_all(fp, 'property')}['Reference']
        rows[ref] = strip(fp)
    return rows


def vias(tree):
    rows = collections.Counter()
    for via in (n for n in tree if tag(n) == 'via'):
        at = tuple(float(atom(v)) for v in find_all(via, 'at')[0][1:3])
        rows[(at, atom(find_all(via, 'size')[0][1]), atom(find_all(via, 'drill')[0][1]), atom(find_all(via, 'net')[0][1]))] += 1
    return rows


def zone_name(zone):
    names = find_all(zone, 'name')
    return atom(names[0][1]) if names else ''


def zone_layers(zone):
    return [atom(x) for node in find_all(zone, 'layers') + find_all(zone, 'layer') for x in node[1:]]


def nets(tree):
    names = {atom(n[1]) for n in tree if tag(n) == 'net' and len(n) > 1}
    for fp in find_all(tree, 'footprint'):
        for pad in find_all(fp, 'pad'):
            for net in find_all(pad, 'net'):
                names.add(atom(net[-1]))
    return names


def compare(baseline, candidate):
    a, b = load(baseline), load(candidate)
    fa, fb = footprints(a), footprints(b)
    added_fp, removed_fp = sorted(set(fb) - set(fa)), sorted(set(fa) - set(fb))
    changed_fp = sorted(ref for ref in set(fa) & set(fb) if fa[ref] != fb[ref])
    segs_a, segs_b = top(a, 'segment') + top(a, 'arc'), top(b, 'segment') + top(b, 'arc')
    va, vb = vias(a), vias(b)
    removed_v, added_v = sorted((va - vb).elements()), sorted((vb - va).elements())
    za = collections.Counter(strip(z) for z in find_all(a, 'zone'))
    zb = collections.Counter(strip(z) for z in find_all(b, 'zone'))
    new_zones = [z for z in find_all(b, 'zone') if strip(z) in (zb - za)]
    graphics = ('gr_line', 'gr_rect', 'gr_arc', 'gr_circle', 'gr_poly', 'gr_curve')
    ga = sum((top(a, g) for g in graphics), collections.Counter())
    gb = sum((top(b, g) for g in graphics), collections.Counter())
    texts_a, texts_b = top(a, 'gr_text') + top(a, 'gr_text_box'), top(b, 'gr_text') + top(b, 'gr_text_box')
    setup_a, setup_b = [strip(n) for n in find_all(a, 'setup')], [strip(n) for n in find_all(b, 'setup')]
    layers_a, layers_b = [strip(n) for n in find_all(a, 'layers')[:1]], [strip(n) for n in find_all(b, 'layers')[:1]]
    general_a, general_b = [strip(n) for n in find_all(a, 'general')], [strip(n) for n in find_all(b, 'general')]

    expected_removed = sorted(((float(v['at'][0]), float(v['at'][1])), f"{v['size']:g}", f"{v['drill']:g}", cooler.REMOVED_VIAS['net'])
                              for v in cooler.REMOVED_VIAS['vias'])
    got_removed = sorted((at, f'{float(size):g}', f'{float(drill):g}', net) for at, size, drill, net in removed_v)
    rule_rows = []
    rule_ok = len(new_zones) == 4
    want_layers = sorted(cooler.KEEPOUT_LAYERS)
    for zone in new_zones:
        name = zone_name(zone)
        keep = find_all(zone, 'keepout')
        flags = {atom(k[0]): atom(k[1]) for k in keep[0][1:]} if keep else {}
        pts = [(float(atom(q[1])), float(atom(q[2]))) for poly in find_all(zone, 'polygon') for pn in find_all(poly, 'pts')
               for q in find_all(pn, 'xy')]
        ref = name[len(cooler.KEEPOUT_PREFIX):]
        centre = dict(cooler.MOUNTS).get(ref)
        expected_pts = cooler.keepout_points(centre) if centre else []
        polygon_ok = bool(centre) and len(pts) == len(expected_pts) and all(
            math.dist(a_, b_) <= 1e-5 for a_, b_ in zip(pts, expected_pts))
        inscribed = min((_vip.seg_distance(centre, a_, b_) for a_, b_ in zip(pts, pts[1:] + pts[:1])), default=0) if centre else 0
        expected_flags = {'tracks': 'not_allowed', 'vias': 'not_allowed', 'copperpour': 'not_allowed',
                          'pads': 'allowed', 'footprints': 'allowed'}
        row = {'name': name, 'layers': sorted(zone_layers(zone)), 'keepout': flags, 'vertices': len(pts),
               'polygon_matches_contract': polygon_ok, 'minimum_inscribed_radius_mm': round(inscribed, 6)}
        rule_rows.append(row)
        rule_ok &= (name.startswith(cooler.KEEPOUT_PREFIX) and row['layers'] == want_layers and flags == expected_flags
                    and polygon_ok and inscribed >= cooler.KEEPOUT_MIN_RADIUS_MM - 1e-6)
    rule_ok &= sorted(r['name'] for r in rule_rows) == sorted(cooler.rule_area_name(ref) for ref in cooler.MOUNT_REFS)

    centres = [xy for _, xy in cooler.MOUNTS]
    fa_fill, fb_fill = _vip.fills(a), _vip.fills(b)
    rings_a, rings_b = _vip.fill_rings(a), _vip.fill_rings(b)
    index_a = {k: _ring_index(v) for k, v in rings_a.items()}
    index_b = {k: _ring_index(v) for k, v in rings_b.items()}
    worst_far_deviation = 0.0
    reviewed_hits = {}
    zone_name_by_uuid = {atom(find_all(z, 'uuid')[0][1]): zone_name(z) for z in find_all(b, 'zone')}
    far, changed_vertices, per_zone = [], 0, {}
    for key in sorted(set(fa_fill) | set(fb_fill)):
        lost = fa_fill.get(key, collections.Counter()) - fb_fill.get(key, collections.Counter())
        gained = fb_fill.get(key, collections.Counter()) - fa_fill.get(key, collections.Counter())
        moved = [(v, index_b.get(key, {})) for v in lost.elements()] + [(v, index_a.get(key, {})) for v in gained.elements()]
        if not moved:
            continue
        changed_vertices += len(moved)
        label = f'{zone_name_by_uuid.get(key[0], key[0])}/{key[1]}'
        per_zone[label] = len(moved)
        for (x, y), other in moved:
            x, y = float(x), float(y)
            reach = min(math.hypot(x - cx, y - cy) for cx, cy in centres)
            if reach > FILL_REACH_MM:
                deviation = _boundary_distance(other, x, y)
                worst_far_deviation = max(worst_far_deviation, deviation)
                reviewed = [r for r in REVIEWED_FILL_CHANGES if r['layer'] == key[1] and zone_name_by_uuid.get(key[0]) == r['zone']
                            and r['bounds'][0] <= x <= r['bounds'][2] and r['bounds'][1] <= y <= r['bounds'][3]]
                if deviation > FILL_BOUNDARY_TOL_MM and reviewed:
                    reviewed_hits[reviewed[0]['mount'] + '/' + reviewed[0]['zone']] = reviewed_hits.get(reviewed[0]['mount'] + '/' + reviewed[0]['zone'], 0) + 1
                elif deviation > FILL_BOUNDARY_TOL_MM:
                    far.append({'zone_layer': label, 'xy': [x, y], 'nearest_mount_mm': round(reach, 4),
                                'distance_to_other_revision_boundary_mm': round(deviation, 6)})

    reviewed_rows, reviewed_ok = [], True
    for spec in REVIEWED_FILL_CHANGES:
        x0, y0, x1, y1 = spec['bounds']
        inbox = lambda v: x0 <= float(v[0]) <= x1 and y0 <= float(v[1]) <= y1
        lost_n = gained_outside = gained_inside = 0
        for key in sorted(set(fa_fill) | set(fb_fill)):
            if key[1] != spec['layer'] or zone_name_by_uuid.get(key[0]) != spec['zone']:
                continue
            lost = fa_fill.get(key, collections.Counter()) - fb_fill.get(key, collections.Counter())
            gained = fb_fill.get(key, collections.Counter()) - fa_fill.get(key, collections.Counter())
            for v in lost.elements():
                if inbox(v) and _boundary_distance(index_b.get(key, {}), float(v[0]), float(v[1])) > FILL_BOUNDARY_TOL_MM:
                    lost_n += 1
            for v in gained.elements():
                if inbox(v) and _boundary_distance(index_a.get(key, {}), float(v[0]), float(v[1])) > FILL_BOUNDARY_TOL_MM:
                    if _vip.fill_inside((float(v[0]), float(v[1])), rings_a.get(key, [])):
                        gained_inside += 1
                    else:
                        gained_outside += 1
        exp = spec['expected']
        ok = lost_n <= exp['max_lost_off_boundary_vertices'] and gained_outside <= exp['gained_copper_vertices_allowed']
        reviewed_ok &= ok
        reviewed_rows.append({'mount': spec['mount'], 'zone': spec['zone'], 'layer': spec['layer'], 'lost_off_boundary_vertices': lost_n,
                              'new_boundary_vertices_inside_former_fill': gained_inside, 'gained_copper_vertices': gained_outside,
                              'expected': exp, 'within_bound': ok})

    report = {
        'schema_version': 1, 'revision': cooler.CONTRACT['revision'], 'product': cooler.CONTRACT['product'],
        'baseline': {'path': _rel(baseline), 'sha256': hashlib.sha256(Path(baseline).read_bytes()).hexdigest()},
        'candidate': {'path': _rel(candidate), 'sha256': hashlib.sha256(Path(candidate).read_bytes()).hexdigest()},
        'contract_sha256': hashlib.sha256(cooler.CONTRACT_PATH.read_bytes()).hexdigest(),
        'footprints': {'baseline': len(fa), 'candidate': len(fb), 'added': added_fp, 'removed': removed_fp, 'changed': changed_fp},
        'nets': {'added': sorted(nets(b) - nets(a)), 'removed': sorted(nets(a) - nets(b))},
        'track_items': {'baseline': sum(segs_a.values()), 'candidate': sum(segs_b.values()),
                        'removed': sum((segs_a - segs_b).values()), 'added': sum((segs_b - segs_a).values())},
        'vias': {'baseline': sum(va.values()), 'candidate': sum(vb.values()),
                 'removed': [[list(r[0]), r[1], r[2], r[3]] for r in removed_v], 'added': [[list(r[0]), r[1], r[2], r[3]] for r in added_v]},
        'zones': {'baseline_definitions_retained': all(zb[k] >= n for k, n in za.items()),
                  'added': rule_rows, 'removed': sum((za - zb).values())},
        'filled_copper': {'reach_mm': FILL_REACH_MM, 'boundary_tolerance_mm': FILL_BOUNDARY_TOL_MM,
                          'rule': ('Every changed fill vertex (fracture slits removed) lies within reach_mm of a mount centre, or '
                                   'on the other revision\'s fill boundary within boundary_tolerance_mm (vertex screen; DRC and '
                                   'the connectivity report cover islands and unconnected items).'),
                          'changed_vertices': changed_vertices, 'per_zone_layer': per_zone,
                          'worst_far_vertex_deviation_mm': round(worst_far_deviation, 6),
                          'reviewed_fill_changes': reviewed_rows, 'reviewed_fill_change_vertices_beyond_reach': reviewed_hits,
                          'outside_reach_and_off_boundary': far[:50], 'outside_reach_and_off_boundary_count': len(far)},
    }
    checks = {
        'footprints_unchanged': not added_fp and not removed_fp and not changed_fp,
        'nets_unchanged': not report['nets']['added'] and not report['nets']['removed'],
        'tracks_unchanged': segs_a == segs_b,
        'only_contract_vias_removed': got_removed == expected_removed and not added_v,
        'zone_definitions_retained_and_four_all_layer_rule_areas_added': report['zones']['baseline_definitions_retained']
                                                                         and report['zones']['removed'] == 0 and rule_ok,
        'graphics_text_outline_unchanged': ga == gb and texts_a == texts_b,
        'setup_stackup_layers_unchanged': setup_a == setup_b and layers_a == layers_b and general_a == general_b,
        'fill_changes_local_to_mounts': not far,
        'reviewed_fill_changes_within_bound': reviewed_ok,
    }
    report['checks'] = checks
    report['status'] = 'PASS' if all(checks.values()) else 'FAIL'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = compare(args.baseline, args.candidate)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'checks': report['checks'],
                      'fill_changed_vertices': report['filled_copper']['changed_vertices']}, indent=2))
    raise SystemExit(0 if report['status'] == 'PASS' else 1)


if __name__ == '__main__':
    main()
