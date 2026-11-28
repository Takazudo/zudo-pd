#!/usr/bin/env python3
"""Semantic change boundary between a pre-A1 and an A1 Board B (both natively refilled).

Pure Python (scripts/schgen/sexp.py). UUIDs and filled-polygon caches are ignored;
everything else that defines components, nets, outline, stackup, copper items,
zone definitions and back artwork is compared. The expected A1 boundary is
asserted, so an unrelated change fails.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/schgen'))
sys.path.insert(0, str(ROOT / 'scripts/pcb'))
from sexp import atom, find_all, load  # noqa: E402
import board_b_cooler as cooler  # noqa: E402

IGNORED = {'uuid', 'tstamp', 'filled_polygon', 'filled_areas_thickness'}


def strip(node):
    if not isinstance(node, list):
        return atom(node) if isinstance(node, tuple) else node
    if node and isinstance(node[0], tuple) and atom(node[0]) in IGNORED:
        return None
    return tuple(v for v in (strip(child) for child in node) if v is not None)


def tag(node):
    return atom(node[0]) if isinstance(node, list) and node else None


def props(fp):
    return {atom(n[1]): atom(n[2]) for n in find_all(fp, 'property')}


def footprints(tree):
    return {props(fp)['Reference']: strip(fp) for fp in find_all(tree, 'footprint')}


def segments(tree):
    rows = collections.Counter()
    for seg in find_all(tree, 'segment'):
        s = tuple(float(atom(v)) for v in find_all(seg, 'start')[0][1:])
        e = tuple(float(atom(v)) for v in find_all(seg, 'end')[0][1:])
        rows[(tuple(sorted((s, e))), atom(find_all(seg, 'width')[0][1]), atom(find_all(seg, 'layer')[0][1]),
              atom(find_all(seg, 'net')[0][1]))] += 1
    return rows


def zones(tree):
    rows = collections.Counter()
    for zone in find_all(tree, 'zone'):
        rows[strip(zone)] += 1
    return rows


def top(tree, name):
    return collections.Counter(strip(n) for n in tree if tag(n) == name)


def nets(tree):
    names = set()
    for node in tree:
        if tag(node) == 'net' and len(node) > 2:
            names.add(atom(node[2]))
    for pad in find_all(tree, 'pad'):
        for net in find_all(pad, 'net'):
            names.add(atom(net[-1]))
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    a, b = load(args.baseline), load(args.candidate)
    fa, fb = footprints(a), footprints(b)
    added_fp = sorted(set(fb) - set(fa))
    removed_fp = sorted(set(fa) - set(fb))
    changed_fp = sorted(ref for ref in set(fa) & set(fb) if fa[ref] != fb[ref])
    sa, sb = segments(a), segments(b)
    removed_seg = sorted((sa - sb).elements())
    added_seg = sorted((sb - sa).elements())
    za, zb = zones(a), zones(b)
    va, vb = top(a, 'via'), top(b, 'via')
    ga, gb = top(a, 'gr_line') + top(a, 'gr_rect') + top(a, 'gr_arc'), top(b, 'gr_line') + top(b, 'gr_rect') + top(b, 'gr_arc')
    polys_a, polys_b = top(a, 'gr_poly'), top(b, 'gr_poly')
    texts_a, texts_b = top(a, 'gr_text'), top(b, 'gr_text')
    setup_a, setup_b = [strip(n) for n in find_all(a, 'setup')], [strip(n) for n in find_all(b, 'setup')]
    layers_a, layers_b = [strip(n) for n in find_all(a, 'layers')[:1]], [strip(n) for n in find_all(b, 'layers')[:1]]
    report = {
        'schema_version': 1,
        'baseline': {'path': str(args.baseline), 'sha256': hashlib.sha256(args.baseline.read_bytes()).hexdigest()},
        'candidate': {'path': str(args.candidate), 'sha256': hashlib.sha256(args.candidate.read_bytes()).hexdigest()},
        'footprints': {'baseline': len(fa), 'candidate': len(fb), 'added': added_fp, 'removed': removed_fp, 'changed': changed_fp},
        'nets': {'added': sorted(nets(b) - nets(a)), 'removed': sorted(nets(a) - nets(b))},
        'segments': {'removed': [list(map(list, r[0])) + list(r[1:]) for r in removed_seg],
                     'added': [list(map(list, r[0])) + list(r[1:]) for r in added_seg]},
        'vias_identical': va == vb, 'via_count': sum(vb.values()),
        'zone_definitions': {'baseline_retained': all(zb[k] >= n for k, n in za.items()),
                             'added': sum((zb - za).values()), 'removed': sum((za - zb).values())},
        'edge_cuts_and_board_graphics_identical': ga == gb,
        'board_text_identical': texts_a == texts_b,
        'setup_and_stackup_identical': setup_a == setup_b,
        'layer_table_identical': layers_a == layers_b,
        'board_graphic_polygons': {'removed': sum((polys_a - polys_b).values()), 'added': sum((polys_b - polys_a).values())},
    }
    expected_segments = {tuple(sorted(map(tuple, (seg['start'], seg['end'])))) for seg in cooler.GND_DETOUR['replaces']}
    detour = {tuple(sorted((tuple(s), tuple(e)))) for s, e in cooler.detour_segments()}
    checks = {
        'only_cooler_footprints_added': added_fp == sorted(cooler.COOLER_REFS) and not removed_fp and not changed_fp,
        'nets_unchanged': not report['nets']['added'] and not report['nets']['removed'],
        'only_reviewed_segments_replaced': {r[0] for r in removed_seg} == expected_segments and {r[0] for r in added_seg} == detour
                                           and all(r[1:] == ('1', 'F.Cu', 'GND') for r in removed_seg + added_seg),
        'vias_unchanged': va == vb,
        'six_copper_zone_definitions_retained_and_four_rule_areas_added': report['zone_definitions'] == {'baseline_retained': True, 'added': 4, 'removed': 0},
        'outline_text_setup_stackup_unchanged': ga == gb and texts_a == texts_b and setup_a == setup_b and layers_a == layers_b,
    }
    def poly_bounds(node):
        pts = [tuple(float(atom(v)) for v in xy[1:3]) for pts_node in find_all(node, 'pts') for xy in find_all(pts_node, 'xy')]
        return min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts)
    half = cooler.DRILL_MM / 2 + .3 + 1e-6
    def touches_clip(node):
        x0, y0, x1, y1 = poly_bounds(node)
        return any(x0 <= x + half and x1 >= x - half and y0 <= y + half and y1 >= y - half for _, (x, y) in cooler.COOLER_HOLES)
    changed_polys = [n for n in find_all(a, 'gr_poly') if strip(n) in (polys_a - polys_b)] + \
                    [n for n in find_all(b, 'gr_poly') if strip(n) in (polys_b - polys_a)]
    checks['artwork_changes_only_at_cooler_openings'] = (sum((polys_a - polys_b).values()) == sum((polys_b - polys_a).values())
                                                         and all(touches_clip(n) for n in changed_polys))
    report['checks'] = checks
    report['status'] = 'PASS' if all(checks.values()) else 'FAIL'
    report['note'] = ('Back-artwork polygons belong to footprints/groups or gr_poly nodes; any gr_poly difference is listed above '
                      'and must equal the A1 clipping recorded in the apply receipt.')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'checks': checks, 'board_graphic_polygons': report['board_graphic_polygons']}, indent=2))
    raise SystemExit(0 if report['status'] == 'PASS' else 1)


if __name__ == '__main__':
    main()
