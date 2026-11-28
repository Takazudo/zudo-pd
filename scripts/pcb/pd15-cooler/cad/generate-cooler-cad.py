#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = [
#   "cadquery==2.6.1",
#   "cadquery-ocp==7.8.1.1.post1",
#   "shapely==2.1.2",
#   "numpy==2.5.5",
#   "matplotlib==3.11.2",
#   "pillow==13.0.0",
#   "ezdxf==1.4.5",
#   "reportlab==5.1.2",
# ]
# ///
"""Generate the PD15-Cooler-A1 CAD, drawings, tables, screens and drawing pack.

    uv run scripts/pcb/pd15-cooler/cad/generate-cooler-cad.py           # write outputs
    uv run scripts/pcb/pd15-cooler/cad/generate-cooler-cad.py --check   # regenerate to a temp dir and byte-compare

Inputs: boards/board-b/cooling/mechanical.json (canonical contract), the final
Board B and P15 PCB files, and the adhesive-leg spec (stack drawing only).
Outputs go to manufacturing/pd15-cooler/. This program never edits a PCB and does
not run KiCad; native KiCad verification is a separate record.
"""
import argparse
import filecmp
import importlib.metadata
import json
import os
import platform
import sys
import tempfile
from pathlib import Path

# ezdxf orders some DXF objects by set iteration; a fixed hash seed keeps the bytes stable.
if os.environ.get('PYTHONHASHSEED') != '0':
    os.execve(sys.executable, [sys.executable, *sys.argv], {**os.environ, 'PYTHONHASHSEED': '0'})

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from cooler_common import (DEFAULT_BOARD_B, DEFAULT_BOARD_P15, DEFAULT_CONTRACT, DEFAULT_LEG_SPEC,  # noqa: E402
                           DEFAULT_OUTPUT, GENERATION_DATE_JST, ROOT, Contract, rel, sha256)

sys.path.insert(0, str(ROOT / 'scripts/pcb'))
from board_b_layout import pd_to_board_b  # noqa: E402

import drawings  # noqa: E402
import pack  # noqa: E402
import parts  # noqa: E402
import pcb_geometry  # noqa: E402
import screens  # noqa: E402

DEPENDENCIES = ['cadquery', 'cadquery-ocp', 'shapely', 'numpy', 'matplotlib', 'pillow', 'ezdxf', 'reportlab']
GENERATOR_FILES = ['generate-cooler-cad.py', 'cooler_common.py', 'pcb_geometry.py', 'parts.py', 'screens.py',
                   'drawings.py', 'pack.py']
HAND_WRITTEN = {'README.md'}


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')


def generate(args, out, label_root):
    contract = Contract(args.contract)
    if not args.board_b.is_file() or not args.board_p15.is_file():
        raise SystemExit('Board B or P15 PCB input is missing')
    cad_dir, drw_dir = out / 'cad', out / 'drawings'
    cad_dir.mkdir(parents=True, exist_ok=True)
    drw_dir.mkdir(parents=True, exist_ok=True)

    board = pcb_geometry.read_pcb(args.board_b)
    p15 = pcb_geometry.read_pcb(args.board_p15)
    p15_outline = pcb_geometry.p15_projection(p15, pd_to_board_b)
    leg = json.loads(args.leg_spec.read_text()) if args.leg_spec and args.leg_spec.is_file() else None

    cad_check = parts.export_all(contract, cad_dir)
    plate = contract.plate_geom()
    screen, patches = screens.geometric_screen(contract, board, p15, plate, cad_check)
    screen['cad_validation'] = cad_check
    thermal = screens.thermal_table(contract, plate.area)
    write_json(out / 'geometric-screen.json', screen)
    write_json(out / 'thermal-sensitivity.json', thermal)

    ctx = drawings.Ctx(contract, board, p15, p15_outline, patches, screen, leg)
    drawings.csv_tables(ctx, cad_dir)
    drawings.all_drawings(ctx, drw_dir)
    pack.build_pack(ctx, drw_dir, out / f'{contract.revision}-Drawings.pdf', screen, thermal)

    outputs = sorted(p for p in out.rglob('*') if p.is_file() and p.name not in HAND_WRITTEN and p.name != 'generation-receipt.json')
    inputs = {'contract': args.contract, 'board_b_pcb': args.board_b, 'board_p15_pcb': args.board_p15}
    if leg is not None:
        inputs['adhesive_leg_spec'] = args.leg_spec
    receipt = {
        'schema_version': 1,
        'revision': contract.revision,
        'date_jst': GENERATION_DATE_JST,
        'status': 'Design files for fabrication review. Not physically qualified.',
        'native_kicad_statement': ('This generator parses saved KiCad files only and never runs KiCad. Native KiCad load, refill, '
                                   'DRC, parity and connectivity verification of Board B is a separate record and is not '
                                   'established by these outputs.'),
        'contract_sha256': contract.sha256,
        'inputs': {k: {'path': rel(v), 'sha256': sha256(v)} for k, v in inputs.items()},
        'generator': {'entry': rel(HERE / 'generate-cooler-cad.py'),
                      'files': {rel(HERE / f): sha256(HERE / f) for f in GENERATOR_FILES} |
                      {rel(ROOT / 'scripts/schgen/sexp.py'): sha256(ROOT / 'scripts/schgen/sexp.py'),
                       rel(ROOT / 'scripts/pcb/board_b_layout.py'): sha256(ROOT / 'scripts/pcb/board_b_layout.py')}},
        'runtime': {'python': platform.python_version(),
                    'dependencies': {d: importlib.metadata.version(d) for d in DEPENDENCIES}},
        'determinism': ('STEP FILE_NAME timestamp/name fixed; DXF fixed metadata; SVG hash salt and no date; PNG without '
                        'software tag; PDF in ReportLab invariant mode. Byte reproducibility assumes the pinned runtime.'),
        'outputs': [{'path': f'{label_root}/{p.relative_to(out).as_posix()}', 'sha256': sha256(p), 'bytes': p.stat().st_size}
                    for p in outputs],
    }
    write_json(out / 'generation-receipt.json', receipt)
    return screen, thermal, receipt


def remove_previous_outputs(out, label_root):
    """Keep only the latest outputs: delete every file the previous receipt listed before regenerating."""
    receipt = out / 'generation-receipt.json'
    if not receipt.is_file():
        return
    for row in json.loads(receipt.read_text()).get('outputs', []):
        path = out / row['path'].removeprefix(label_root + '/')
        if path.resolve().is_relative_to(out.resolve()) and path.is_file():
            path.unlink()
    receipt.unlink()


def compare(generated, committed):
    drift = []
    gen = {p.relative_to(generated).as_posix() for p in generated.rglob('*') if p.is_file()}
    com = {p.relative_to(committed).as_posix() for p in committed.rglob('*') if p.is_file() and p.name not in HAND_WRITTEN} if committed.is_dir() else set()
    for name in sorted(gen - com):
        drift.append(f'missing committed output: {name}')
    for name in sorted(com - gen):
        drift.append(f'stale committed file not produced by the generator: {name}')
    for name in sorted(gen & com):
        if not filecmp.cmp(generated / name, committed / name, shallow=False):
            drift.append(f'content drift: {name}')
    return drift


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--contract', type=Path, default=DEFAULT_CONTRACT)
    ap.add_argument('--board-b', type=Path, default=DEFAULT_BOARD_B)
    ap.add_argument('--board-p15', type=Path, default=DEFAULT_BOARD_P15)
    ap.add_argument('--leg-spec', type=Path, default=DEFAULT_LEG_SPEC)
    ap.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    ap.add_argument('--check', action='store_true', help='regenerate into a temporary directory and byte-compare; write nothing')
    args = ap.parse_args()
    for name in ('contract', 'board_b', 'board_p15', 'leg_spec', 'output'):
        setattr(args, name, getattr(args, name).resolve())
    label_root = rel(args.output)
    if args.check:
        with tempfile.TemporaryDirectory(prefix='pd15-cooler-check-') as tmp:
            screen, _, _ = generate(args, Path(tmp), label_root)
            drift = compare(Path(tmp), args.output)
        if drift:
            print('PD15 cooler outputs DRIFT:\n  ' + '\n  '.join(drift))
            return 1
        print(f'PD15 cooler outputs reproduce byte-for-byte ({label_root}); screen {screen["status"]}')
        return 0
    remove_previous_outputs(args.output, label_root)
    screen, thermal, receipt = generate(args, args.output, label_root)
    print(json.dumps({'status': screen['status'], 'plate_area_mm2': screen['plate']['net_area_mm2'],
                      'plate_mass_g': screen['plate']['nominal_mass_g'], 'outputs': len(receipt['outputs']) + 1}, indent=2))
    return 0 if not screen['failures'] else 2


if __name__ == '__main__':
    sys.exit(main())
