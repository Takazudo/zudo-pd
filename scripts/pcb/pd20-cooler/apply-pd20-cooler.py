#!/usr/bin/env python3
"""One-time PD20-Cooler-A1 edit of the saved B20 PCB (retained for provenance and replay).

Run with KiCad 10.0.6 Python (scripts/pcb/pd15-cooler/kicad-native.sh). Reads the
saved front-only B20, removes the five reviewed GND stitching vias that lie inside
the H5/H6 copper exclusions, and adds the four PD20_COOLER_H4..H7 rule areas on all
four copper layers from boards/board-b20-draft/cooling/mechanical.json. Writes a NEW
unrefilled PCB; refill, DRC/parity and verification follow in
scripts/pcb/board-b20/finalize_refill.py and the PD20 native acceptance driver.

The edit is bound to the pre-cooler B20 (SHA-256 in the contract) and matches the
removed vias by position, net, size and drill, never by UUID. It adds no hole and
moves nothing. It must not be run over an already adopted board.

--omit-layer is a negative-control option only: it builds a deliberately defective
candidate whose rule areas skip one copper layer, so the verifiers can prove they
reject it. Such an output is never adopted.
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

BASELINE_SHA256 = cooler.CONTRACT['provenance']['baseline_b20_sha256']


def counts(board):
    return {
        'footprints': len(board.GetFootprints()),
        'tracks': sum(1 for t in board.GetTracks() if not isinstance(t, p.PCB_VIA)),
        'vias': sum(1 for t in board.GetTracks() if isinstance(t, p.PCB_VIA)),
        'zones': len(board.Zones()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--omit-layer', choices=cooler.KEEPOUT_LAYERS, help='NEGATIVE CONTROL ONLY')
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit('Refusing to overwrite; choose a new output path')
    digest = hashlib.sha256(args.baseline.read_bytes()).hexdigest()
    if digest != BASELINE_SHA256:
        raise SystemExit(f'Baseline drift ({digest}); review the current source before applying PD20-Cooler-A1')
    board = p.LoadBoard(str(args.baseline))
    before = counts(board)
    if len(list(board.GetEnabledLayers().CuStack())) != 4:
        raise SystemExit('B20 must have four copper layers')
    cooler.verify_support_roles(board, p)
    removed = []
    # Keep removed native items referenced until after SaveBoard (see the PD15 apply script).
    retained = []
    for spec, hits in cooler.matching_removed_vias(board, p):
        if len(hits) != 1:
            raise SystemExit(f'Expected exactly one GND via at {spec["at"]}, found {len(hits)}')
        via = hits[0]
        removed.append({'at_mm': spec['at'], 'net': via.GetNetname(), 'size_mm': spec['size'], 'drill_mm': spec['drill'],
                        'baseline_uuid': via.m_Uuid.AsString(), 'mount': spec['mount']})
        board.Remove(via)
        retained.append(via)
    layers = [name for name in cooler.KEEPOUT_LAYERS if name != args.omit_layer]
    cooler.add_rule_areas(board, p, layers)
    after = counts(board)
    assert after['footprints'] == before['footprints'] and after['tracks'] == before['tracks']
    assert after['vias'] == before['vias'] - len(removed) and after['zones'] == before['zones'] + 4
    args.output.parent.mkdir(parents=True, exist_ok=True)
    p.SaveBoard(str(args.output), board)
    receipt = {
        'schema_version': 1, 'revision': cooler.CONTRACT['revision'], 'product': cooler.CONTRACT['product'],
        'tool': 'KiCad ' + p.Version() + ' pcbnew',
        'negative_control': ({'omitted_layer': args.omit_layer, 'adoptable': False} if args.omit_layer else None),
        'baseline_sha256': digest, 'output_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
        'contract_sha256': hashlib.sha256(cooler.CONTRACT_PATH.read_bytes()).hexdigest(),
        'helper_sha256': hashlib.sha256(Path(cooler.__file__).read_bytes()).hexdigest(),
        'removed_vias': removed,
        'added_rule_areas': [{'name': cooler.rule_area_name(ref), 'center_mm': list(xy), 'layers': layers} for ref, xy in cooler.MOUNTS],
        'counts_before': before, 'counts_after': after,
        'state': 'UNREFILLED native save; refill, DRC/parity and verification follow separately',
    }
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
