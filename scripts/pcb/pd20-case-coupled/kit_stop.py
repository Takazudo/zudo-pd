#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = [
#   "cadquery==2.6.1",
#   "cadquery-ocp==7.8.1.1.post1",
#   "shapely==2.1.2",
#   "numpy==2.5.5",
#   "ezdxf==1.4.5",
# ]
# ///
"""CAD for the 1.17 mm stop of the PD20 case-coupled kit (CAD ONLY; nothing machined, ordered or measured).

    uv run scripts/pcb/pd20-case-coupled/kit_stop.py           # write manufacturing/pd20-case-coupled/kit/
    uv run scripts/pcb/pd20-case-coupled/kit_stop.py --check   # regenerate and compare byte-for-byte

It uses the PD20-Cooler-A1 stop generator (`build_stop` in scripts/pcb/pd20-cooler/cad/parts.py) unchanged, with the
contract's stop definition and one changed value, the height. The cooler contract, its stop set and its CAD are not
modified: the part belongs to the case-coupled kit only (OSC Hole Field decision DS-253).
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/pcb/pd20-cooler/cad'))
sys.path.insert(0, str(ROOT / 'scripts/pcb/pd20-mount'))
from cooler_common import Contract  # noqa: E402
from mount_envelope import CASE_COUPLED_GAP_FLOOR_MM, CASE_COUPLED_KIT_STOP_MM  # noqa: E402
import parts  # noqa: E402

OUT = ROOT / 'manufacturing/pd20-case-coupled/kit'
INPUTS = {
    'cooler_contract': 'boards/board-b20-draft/cooling/mechanical.json',
    'stop_generator': 'scripts/pcb/pd20-cooler/cad/parts.py',
    'acceptance_owner': 'scripts/pcb/pd20-mount/mount_envelope.py',
    'this_program': 'scripts/pcb/pd20-case-coupled/kit_stop.py',
}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def generate(out):
    contract = Contract()
    base = contract.mount['custom_stop']
    height = CASE_COUPLED_KIT_STOP_MM
    if height in base['selectable_heights'] or not min(base['selectable_heights']) < height < max(base['selectable_heights']):
        raise SystemExit('The kit stop must be a new height inside the contract stop range')
    name = f"{base['part']}-{round(height * 100)}"
    stop = dict(base, part=name, height=height)
    shape = parts.build_stop(SimpleNamespace(mount={'custom_stop': stop}))
    out.mkdir(parents=True, exist_ok=True)
    parts.export_step(shape, out / f'{name}.step')
    box = shape.val().BoundingBox()
    record = {
        'schema_version': 1,
        'status': 'CAD ONLY. Case-coupled kit part; nothing is machined, ordered, fitted or measured.',
        'source': 'OSC Hole Field decision DS-253 (b), 2026-11-30. Acceptance rule and failure path: '
                  'boards/board-b20-draft/mount-envelope.json, case_coupled_mode.inner_gap_acceptance.',
        'applies_to': 'Case-coupled mode only. The PD20-Cooler-A1 contract stop set '
                      f"{base['selectable_heights']} mm is unchanged.",
        'part': name, 'quantity_per_kit': 4, 'matched_set': True,
        'material': base['material'], 'od_mm': base['od'], 'bore_mm': base['bore'], 'height_mm': height,
        'height_tolerance_mm': base['height_tolerance'], 'matched_set_height_spread_max_mm': base['matched_set_height_spread_max'],
        'general_diameter_tolerance_mm': base['general_diameter_tolerance'], 'face_parallelism_mm': base['face_parallelism'],
        'tolerances_basis': 'Copied from the contract stop PD20-CS-A1; only the height differs.',
        'kit_stop_set_mm': sorted(set(base['selectable_heights']) | {height}),
        'acceptance_floor_mm': CASE_COUPLED_GAP_FLOOR_MM,
        'note': 'The height tolerance (0.02 mm) is larger than the 0.012 mm calculated margin of the acceptance sweep. '
                'Acceptance is by the measured W1 / W3 gaps, not by the stop height.',
        'cad_check': {'solids': len(shape.solids().vals()), 'valid': bool(shape.val().isValid()),
                      'bounding_box_mm': [round(box.xlen, 6), round(box.ylen, 6), round(box.zlen, 6)],
                      'volume_mm3': round(shape.val().Volume(), 6)},
        'inputs_sha256': {key: sha256(ROOT / path) for key, path in INPUTS.items()}, 'input_paths': INPUTS,
        'outputs_sha256': {f'{name}.step': sha256(out / f'{name}.step')},
        'not_run': ['machining', 'height and parallelism inspection', 'fit on the M3 screw', 'gap measurement', 'supplier quote or order'],
    }
    (out / 'kit.json').write_text(json.dumps(record, indent=1, ensure_ascii=False) + '\n')
    return name


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if not args.check:
        print(f'Wrote {OUT.relative_to(ROOT)}/{generate(OUT)}.step and kit.json')
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        name = generate(Path(tmp))
        for f in (f'{name}.step', 'kit.json'):
            if not (OUT / f).is_file() or (OUT / f).read_bytes() != (Path(tmp) / f).read_bytes():
                print(f'FAIL: {OUT.relative_to(ROOT)}/{f} is missing or differs from the regenerated file', file=sys.stderr)
                return 1
    print(f'PASS: {OUT.relative_to(ROOT)} reproduces byte-for-byte (CAD ONLY)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
