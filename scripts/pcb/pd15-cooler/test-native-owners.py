#!/usr/bin/env python3
"""Native checks of the PD15 cooler source owners on a fresh Board B placement.

Run with KiCad 10.0.6 Python on a placement written by scripts/pcb/place-board-b.py.
Proves that the placer emits H8-H11 and their rule areas without disturbing H1-H7,
and that the finishing/routing precheck accepts exactly those rule areas while
rejecting copper pours and unreviewed or missing areas. Never saves a board.
"""
import argparse
import json
from pathlib import Path
import sys

import wx
_KICAD_APP = wx.App(False)
import pcbnew as p

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/pcb'))
import board_b_cooler as cooler  # noqa: E402
from board_b_layout import MOUNTING_HOLES, SUPPORT_REFS  # noqa: E402


def rejects(cases, name, call, reason):
    try:
        call()
    except ValueError as error:
        if reason not in str(error):
            raise AssertionError(f'{name}: failed for an unintended reason: {error}')
        cases.append(name)
    else:
        raise AssertionError('Negative control accepted: ' + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('placement', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    board = p.LoadBoard(str(args.placement))
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    roles = []
    for i, (x, y) in enumerate(MOUNTING_HOLES, 1):
        ref = 'H' + str(i)
        expected = 'zudo-pd:MountingHole_HC11_3mm' if ref in SUPPORT_REFS else 'zudo-pd:MountingHole_M3'
        fp = fps[ref]
        pos = fp.GetPosition()
        assert fp.GetFPIDAsString() == expected, f'{ref}: role changed to {fp.GetFPIDAsString()}'
        assert abs(p.ToMM(pos.x) - x) < 1e-3 and abs(p.ToMM(pos.y) - y) < 1e-3, f'{ref}: moved'
        roles.append({'reference': ref, 'footprint': expected, 'center_mm': [x, y]})
    mounts = cooler.verify_holes(board, p)
    areas = cooler.verify_rule_areas(board, p)
    cooler.require_unflooded_placement(board, p)
    cases = []

    def with_copper_zone():
        b = p.LoadBoard(str(args.placement))
        zone = p.ZONE(b)
        zone.SetLayer(p.B_Cu)
        zone.SetNet(b.FindNet('GND'))
        zone.Outline().NewOutline()
        for x, y in [(1, 1), (5, 1), (5, 5), (1, 5)]:
            zone.Outline().Append(p.FromMM(x), p.FromMM(y))
        b.Add(zone)
        cooler.require_unflooded_placement(b, p)

    def with_unknown_rule_area():
        b = p.LoadBoard(str(args.placement))
        zone = p.ZONE(b)
        zone.SetIsRuleArea(True)
        zone.SetZoneName('UNREVIEWED')
        zone.SetLayer(p.F_Cu)
        zone.Outline().NewOutline()
        for x, y in [(1, 1), (5, 1), (5, 5), (1, 5)]:
            zone.Outline().Append(p.FromMM(x), p.FromMM(y))
        b.Add(zone)
        cooler.require_unflooded_placement(b, p)

    def without_h10_area():
        b = p.LoadBoard(str(args.placement))
        b.Remove(next(z for z in b.Zones() if z.GetZoneName() == 'PD15_COOLER_H10'))
        cooler.require_unflooded_placement(b, p)

    rejects(cases, 'pre-existing copper pour on a placement', with_copper_zone, 'unflooded placement')
    rejects(cases, 'unreviewed rule area', with_unknown_rule_area, 'Unreviewed rule area')
    rejects(cases, 'missing H10 cooler rule area', without_h10_area, 'missing/extra')
    report = {'status': 'PASS', 'placement': str(args.placement), 'tool': 'KiCad ' + p.Version(),
              'h1_h7_roles': roles, 'cooler_mounts': mounts, 'cooler_rule_areas': areas,
              'finish_precheck_negative_controls': cases}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': 'PASS', 'negative_controls': cases}))


if __name__ == '__main__':
    main()
