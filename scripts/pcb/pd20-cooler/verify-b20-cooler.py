#!/usr/bin/env python3
"""Native PD20-Cooler-A1 verification of a refilled B20 (KiCad 10.0.6 Python).

Checks, on the saved native fills: four copper layers; H4-H7 keep the shared HC-11
footprint, Ø3.0 NPTH, no net and their contract positions; exactly four
PD20_COOLER_H4..H7 rule areas, each on every copper layer and forbidding tracks,
vias and pours with a >= 3.5 mm inscribed radius; no copper pad, track, via,
graphic or filled polygon inside any Ø7 mm circle on any layer; the five contract
GND vias are absent; every fitted footprint stays on F.Cu.

--self-test additionally mutates in-memory copies to prove rejection: a rule area
missing In1.Cu, one missing In2.Cu, a via inside an exclusion, an In2.Cu track
inside an exclusion and a restored removed via. A mutation that is not rejected
fails the run.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import wx
_KICAD_APP = wx.App(False)
import pcbnew as p

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/pcb/pd20-cooler'))
import b20_cooler as cooler  # noqa: E402


def verify(board):
    layers = [p.BOARD.GetStandardLayerName(l) for l in board.GetEnabledLayers().CuStack()]
    rear = sorted(fp.GetReference() for fp in board.GetFootprints()
                  if fp.GetLayer() == p.B_Cu and not fp.GetAttributes() & p.FP_BOARD_ONLY)
    if rear:
        raise ValueError(f'Fitted footprints on B.Cu: {rear}')
    return {
        'copper_layers': layers,
        'support_roles': cooler.verify_support_roles(board, p),
        'rule_areas': cooler.verify_rule_areas(board, p),
        'copper_exclusion': cooler.verify_copper_exclusion(board, p),
        'removed_vias': cooler.verify_removed_vias(board, p),
        'rear_fitted_footprints': rear,
    }


def mutate_layer(board, ref, layer):
    zone = next(z for z in board.Zones() if z.GetZoneName() == cooler.rule_area_name(ref))
    lset = zone.GetLayerSet()
    lset.RemoveLayer(layer)
    zone.SetLayerSet(lset)


def add_via(board, xy, net='GND'):
    via = p.PCB_VIA(board)
    via.SetPosition(p.VECTOR2I(p.FromMM(xy[0]), p.FromMM(xy[1])))
    via.SetWidth(p.FromMM(0.8))
    via.SetDrill(p.FromMM(0.3))
    via.SetNet(board.FindNet(net))
    board.Add(via)


def add_track(board, a, b, layer):
    track = p.PCB_TRACK(board)
    track.SetStart(p.VECTOR2I(p.FromMM(a[0]), p.FromMM(a[1])))
    track.SetEnd(p.VECTOR2I(p.FromMM(b[0]), p.FromMM(b[1])))
    track.SetWidth(p.FromMM(0.2))
    track.SetLayer(layer)
    track.SetNet(board.FindNet('GND'))
    board.Add(track)


def add_filled_zone(board, center, layer):
    """A non-rule-area GND pour whose saved fill lies inside an exclusion (as if refilled around the rule area)."""
    x, y = center
    square = [(x - .8, y - .8), (x + .8, y - .8), (x + .8, y + .8), (x - .8, y + .8)]
    zone = p.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(board.FindNet('GND'))
    zone.Outline().NewOutline()
    fill = p.SHAPE_POLY_SET()
    fill.NewOutline()
    for px, py in square:
        zone.Outline().Append(p.FromMM(px), p.FromMM(py))
        fill.Append(p.FromMM(px), p.FromMM(py))
    zone.SetFilledPolysList(layer, fill)
    zone.SetIsFilled(True)
    board.Add(zone)


def self_test(path):
    """Each mutation is checked by its intended guard and must fail with the expected reason."""
    h5 = dict(cooler.MOUNTS)['H5']
    h6 = dict(cooler.MOUNTS)['H6']
    h7 = dict(cooler.MOUNTS)['H7']
    removed = cooler.REMOVED_VIAS['vias'][0]['at']
    cases = [
        ('rule area H4 missing In1.Cu', lambda b: mutate_layer(b, 'H4', p.In1_Cu),
         lambda b: cooler.verify_rule_areas(b, p), "PD20_COOLER_H4: copper exclusion missing on ['In1.Cu']"),
        ('rule area H6 missing In2.Cu', lambda b: mutate_layer(b, 'H6', p.In2_Cu),
         lambda b: cooler.verify_rule_areas(b, p), "PD20_COOLER_H6: copper exclusion missing on ['In2.Cu']"),
        ('via inside H5 exclusion', lambda b: add_via(b, (h5[0] + 2.0, h5[1] - 1.0)),
         lambda b: cooler.verify_copper_exclusion(b, p), 'H5: copper inside the'),
        ('In2.Cu track inside H7 exclusion', lambda b: add_track(b, (h7[0] - 2.0, h7[1]), (h7[0] + 2.0, h7[1]), p.In2_Cu),
         lambda b: cooler.verify_copper_exclusion(b, p), "H7: copper inside the"),
        ('filled In1.Cu pour inside H6 exclusion', lambda b: add_filled_zone(b, (h6[0] - 2.0, h6[1]), p.In1_Cu),
         lambda b: cooler.verify_copper_exclusion(b, p), 'filled zone GND on In1.Cu'),
        ('removed GND via restored (removed-via guard alone)', lambda b: add_via(b, removed),
         lambda b: cooler.verify_removed_vias(b, p), f'Removed GND via at {removed} is still present'),
    ]
    rows = []
    for name, mutate, guard, expected in cases:
        board = p.LoadBoard(str(path))
        mutate(board)
        try:
            guard(board)
            rows.append({'case': name, 'expected_reason': expected, 'rejected': False, 'reason_matches': False})
        except ValueError as error:
            rows.append({'case': name, 'expected_reason': expected, 'rejected': True, 'reason': str(error)[:300],
                         'reason_matches': expected in str(error)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pcb', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    report = {'schema_version': 1, 'revision': cooler.CONTRACT['revision'], 'product': cooler.CONTRACT['product'],
              'pcb': (str(args.pcb.resolve().relative_to(ROOT)) if args.pcb.resolve().is_relative_to(ROOT) else args.pcb.name), 'pcb_sha256': hashlib.sha256(args.pcb.read_bytes()).hexdigest(),
              'contract_sha256': hashlib.sha256(cooler.CONTRACT_PATH.read_bytes()).hexdigest(),
              'helper_sha256': hashlib.sha256(Path(cooler.__file__).read_bytes()).hexdigest(),
              'verifier_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'tool': 'KiCad ' + p.Version()}
    try:
        report['result'] = verify(p.LoadBoard(str(args.pcb)))
        status = 'PASS'
    except ValueError as error:
        report['error'] = str(error)
        status = 'FAIL'
    if args.self_test:
        report['negative_controls'] = self_test(args.pcb)
        if not all(row['rejected'] and row['reason_matches'] for row in report['negative_controls']):
            status = 'FAIL'
    report['status'] = status
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': status, 'negative_controls': report.get('negative_controls')}, indent=2))
    raise SystemExit(0 if status == 'PASS' else 1)


if __name__ == '__main__':
    main()
