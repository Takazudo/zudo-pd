#!/usr/bin/env python3
"""One-time PD15-Cooler-A1 edit of the routed Board B (retained for provenance).

Run with KiCad 10.0.6 Python (scripts/pcb/pd15-cooler/kicad-native.sh). Reads the
routed Board B, removes the two reviewed F.Cu GND segments that crossed H9's
copper exclusion, adds the reviewed 1.0 mm GND detour, and adds the four
board-only cooler mounts with their dual-layer rule areas from
boards/board-b/cooling/mechanical.json. Writes a NEW unrefilled PCB; refill,
save, DRC/parity and power/mechanical verification are separate native steps.

The edit is bound to the pre-A1 routed baseline (SHA-256 below) and matches the
replaced segments by endpoints, net, layer and width, never by UUID. It is not a
general router and must not be run over an already-adopted A1 board.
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
sys.path.insert(0, str(ROOT / 'scripts/pcb'))
import board_b_cooler as cooler  # noqa: E402

BASELINE_SHA256 = cooler.CONTRACT['provenance']['baseline_board_b_sha256']


def rounded(vector):
    return (round(p.ToMM(vector.x), 3), round(p.ToMM(vector.y), 3))


def clip_back_artwork(board, retained):
    """Keep the back artwork's documented 0.3 mm gap outside the new NPTH mask openings.

    boards/board-b/artwork/README.md clips artwork >=0.3 mm outside conservative
    pad/mask bounding boxes; apply the same rule to H8-H11 only and leave every
    other artwork polygon untouched.
    """
    group = next((g for g in board.Groups() if g.GetName() == 'Board B back artwork'), None)
    if group is None:
        raise SystemExit('Back artwork group not found')
    gap = 0.3
    mask = p.ToMM(board.GetDesignSettings().m_SolderMaskExpansion)
    half = cooler.DRILL_MM / 2 + mask + gap
    rows = []
    for ref, (x, y) in cooler.COOLER_HOLES:
        clip = p.SHAPE_POLY_SET()
        clip.NewOutline()
        for cx, cy in [(x - half, y - half), (x + half, y - half), (x + half, y + half), (x - half, y + half)]:
            clip.Append(p.FromMM(cx), p.FromMM(cy))
        for item in list(group.GetItems()):
            shape = p.Cast_to_PCB_SHAPE(item) if not isinstance(item, p.PCB_SHAPE) else item
            if not isinstance(shape, p.PCB_SHAPE) or shape.GetLayer() != p.B_SilkS or shape.GetShape() != p.SHAPE_T_POLY:
                continue
            poly = p.SHAPE_POLY_SET(shape.GetPolyShape())
            overlap = p.SHAPE_POLY_SET(poly)
            overlap.BooleanIntersection(clip)
            if overlap.Area() <= 0:
                continue
            before = poly.Area()
            poly.BooleanSubtract(clip)
            poly.Fracture()
            removed_area = (before - poly.Area()) / 1e12
            if poly.OutlineCount() == 0:
                group.RemoveItem(shape)
                board.Remove(shape)
                retained.append(shape)
            else:
                shape.SetPolyShape(poly)
            rows.append({'hole': ref, 'polygon_anchor_mm': [round(p.ToMM(v), 3) for v in (shape.GetPosition().x, shape.GetPosition().y)],
                         'removed_area_mm2': round(removed_area, 4), 'polygon_removed': poly.OutlineCount() == 0})
    return {'rule': f'square mask bounding box (drill {cooler.DRILL_MM} mm, mask expansion {mask} mm) plus {gap} mm',
            'clipped_polygons': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit('Refusing to overwrite; choose a new output path')
    digest = hashlib.sha256(args.baseline.read_bytes()).hexdigest()
    if digest != BASELINE_SHA256:
        raise SystemExit(f'Baseline drift ({digest}); review the current source before applying A1')
    board = p.LoadBoard(str(args.baseline))
    before = {
        'footprints': len(board.GetFootprints()),
        'tracks': sum(1 for t in board.GetTracks() if not isinstance(t, p.PCB_VIA)),
        'vias': sum(1 for t in board.GetTracks() if isinstance(t, p.PCB_VIA)),
        'zones': len(board.Zones()),
    }
    removed = []
    # Keep removed native items referenced until after SaveBoard; letting the
    # SWIG wrapper free them while the board still caches them corrupts memory.
    retained = []
    for old in cooler.GND_DETOUR['replaces']:
        want = {tuple(old['start']), tuple(old['end'])}
        matches = [t for t in board.GetTracks()
                   if type(t) is p.PCB_TRACK and {rounded(t.GetStart()), rounded(t.GetEnd())} == want]
        if len(matches) != 1:
            raise SystemExit(f'Expected one replaced segment {old["start"]}->{old["end"]}, found {len(matches)}')
        track = matches[0]
        if (track.GetNetname() != old['net'] or track.GetLayer() != p.F_Cu
                or abs(p.ToMM(track.GetWidth()) - old['width_mm']) > 1e-6):
            raise SystemExit('Replaced segment net/layer/width differs from the reviewed contract')
        removed.append({'start_mm': old['start'], 'end_mm': old['end'], 'baseline_uuid': old['baseline_uuid']})
        board.Remove(track)
        retained.append(track)
    gnd = board.FindNet(cooler.GND_DETOUR['net'])
    added = []
    for a, b in cooler.detour_segments():
        track = p.PCB_TRACK(board)
        track.SetStart(p.VECTOR2I(p.FromMM(a[0]), p.FromMM(a[1])))
        track.SetEnd(p.VECTOR2I(p.FromMM(b[0]), p.FromMM(b[1])))
        track.SetWidth(p.FromMM(cooler.GND_DETOUR['width_mm']))
        track.SetLayer(p.F_Cu)
        track.SetNet(gnd)
        board.Add(track)
        added.append({'start_mm': a, 'end_mm': b})
    cooler.add_to_board(board, p, ROOT / 'footprints/kicad/zudo-power.pretty')
    clipped = clip_back_artwork(board, retained)
    after = {
        'footprints': len(board.GetFootprints()),
        'tracks': sum(1 for t in board.GetTracks() if not isinstance(t, p.PCB_VIA)),
        'vias': sum(1 for t in board.GetTracks() if isinstance(t, p.PCB_VIA)),
        'zones': len(board.Zones()),
    }
    assert after['footprints'] == before['footprints'] + 4
    assert after['tracks'] == before['tracks'] + len(added) - len(removed)
    assert after['vias'] == before['vias'] and after['zones'] == before['zones'] + 4
    args.output.parent.mkdir(parents=True, exist_ok=True)
    p.SaveBoard(str(args.output), board)
    receipt = {
        'schema_version': 1, 'revision': cooler.CONTRACT['revision'],
        'tool': 'KiCad ' + p.Version() + ' pcbnew',
        'baseline_sha256': digest, 'output_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
        'contract_sha256': hashlib.sha256(cooler.CONTRACT_PATH.read_bytes()).hexdigest(),
        'removed_segments': removed, 'added_segments': added,
        'added_mounts': [ref for ref, _ in cooler.COOLER_HOLES],
        'added_rule_areas': [cooler.rule_area_name(ref) for ref, _ in cooler.COOLER_HOLES],
        'back_artwork_clipping': clipped,
        'counts_before': before, 'counts_after': after,
        'state': 'UNREFILLED native save; refill, DRC/parity and verification follow separately',
    }
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
