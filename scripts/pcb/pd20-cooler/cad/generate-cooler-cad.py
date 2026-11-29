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
"""Generate the PD20-Cooler-A1 CAD, drawings, tables, screens and drawing pack.

    uv run scripts/pcb/pd20-cooler/cad/generate-cooler-cad.py           # write outputs
    uv run scripts/pcb/pd20-cooler/cad/generate-cooler-cad.py --check   # regenerate to a temp dir and byte-compare

Inputs: boards/board-b20-draft/cooling/mechanical.json (canonical PD20 contract), the
final B20 and Board P r3 PCB files, the B20 thermal desk report (loss rows only) and
the adhesive-leg spec (stack drawing only). Outputs go to manufacturing/pd20-cooler/.
This program never edits a PCB and does not run KiCad; native KiCad verification is
a separate record. PD15 cooler files are never read.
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

from cooler_common import (DEFAULT_B20, DEFAULT_B20_CONTRACT, DEFAULT_BOARD_P, DEFAULT_CONTRACT, DEFAULT_LEG_SPEC, DEFAULT_OUTPUT,  # noqa: E402
                           DEFAULT_THERMAL, GENERATION_DATE_JST, ROOT, Contract, rel, sha256)

sys.path.insert(0, str(ROOT / 'scripts/pcb'))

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
    for path in (args.b20, args.board_p, args.thermal):
        if not path.is_file():
            raise SystemExit(f'Input missing: {path}')
    cad_dir, drw_dir = out / 'cad', out / 'drawings'
    cad_dir.mkdir(parents=True, exist_ok=True)
    drw_dir.mkdir(parents=True, exist_ok=True)

    board = pcb_geometry.read_pcb(args.b20)
    board_p = pcb_geometry.read_pcb(args.board_p)
    stack = json.loads(args.b20_contract.read_text())['pd_stack']
    if stack['point_transform'] != 'P(x,y) -> B(y-0.5,x+12)' or stack['board_b_offset_mm'] != [-0.5, 12]:
        raise SystemExit('B20 contract stack transform changed; review the Board P projection')
    dx, dy = stack['board_b_offset_mm']
    bp_outline = pcb_geometry.input_projection(board_p, lambda q: (q[1] + dx, q[0] + dy))
    leg = json.loads(args.leg_spec.read_text()) if args.leg_spec and args.leg_spec.is_file() else None
    thermal_check = json.loads(args.thermal.read_text())
    if thermal_check['input_binding']['inputs_sha256']['pcb'] != board['sha256']:
        raise SystemExit('thermal-check.json is not bound to this B20 PCB; re-derive the desk reports first')

    cad_check = parts.export_all(contract, cad_dir)
    plate = contract.plate_geom()
    screen, patches = screens.geometric_screen(contract, board, plate, cad_check)
    screen['cad_validation'] = cad_check
    survey = screens.mount_site_survey(contract, board)
    compression = screens.compression_screen(contract)
    thermal = screens.thermal_table(contract, plate.area, thermal_check)
    write_json(out / 'geometric-screen.json', screen)
    write_json(out / 'mount-site-survey.json', {k: v for k, v in survey.items() if not k.startswith('_')})
    write_json(out / 'compression-sensitivity.json', compression)
    write_json(out / 'thermal-sensitivity.json', thermal)

    ctx = drawings.Ctx(contract, board, board_p, bp_outline, patches, screen, leg, survey, compression)
    drawings.csv_tables(ctx, cad_dir)
    drawings.all_drawings(ctx, drw_dir)
    pack.build_pack(ctx, drw_dir, out / f'{contract.revision}-Drawings.pdf', screen, thermal, compression)

    outputs = sorted(p for p in out.rglob('*') if p.is_file() and p.name not in HAND_WRITTEN and p.name != 'generation-receipt.json')
    inputs = {'contract': args.contract, 'b20_mechanical_contract': args.b20_contract, 'b20_pcb': args.b20, 'board_p_pcb': args.board_p, 'b20_thermal_check': args.thermal}
    if leg is not None:
        inputs['pd20_corner_support_spec'] = args.leg_spec
    receipt = {
        'schema_version': 1,
        'revision': contract.revision,
        'product': 'PD20',
        'date_jst': GENERATION_DATE_JST,
        'status': 'Design files for fabrication review. Not physically qualified.',
        'native_kicad_statement': ('This generator parses saved KiCad files only and never runs KiCad. Native KiCad load, refill, '
                                   'DRC, parity and connectivity verification of B20 is a separate record and is not '
                                   'established by these outputs.'),
        'contract_sha256': contract.sha256,
        'inputs': {k: {'path': rel(v), 'sha256': sha256(v)} for k, v in inputs.items()},
        'generator': {'entry': rel(HERE / 'generate-cooler-cad.py'),
                      'files': {rel(HERE / f): sha256(HERE / f) for f in GENERATOR_FILES} |
                      {rel(ROOT / 'scripts/schgen/sexp.py'): sha256(ROOT / 'scripts/schgen/sexp.py')}},
        'runtime': {'python': platform.python_version(),
                    'dependencies': {d: importlib.metadata.version(d) for d in DEPENDENCIES}},
        'determinism': ('STEP FILE_NAME timestamp/name fixed; DXF fixed metadata; SVG hash salt and no date; PNG without '
                        'software tag; PDF in ReportLab invariant mode. Byte reproducibility assumes the pinned runtime.'),
        'outputs': [{'path': f'{label_root}/{p.relative_to(out).as_posix()}', 'sha256': sha256(p), 'bytes': p.stat().st_size}
                    for p in outputs],
    }
    write_json(out / 'generation-receipt.json', receipt)
    failures = screen['failures'] + compression['failures'] + (
        ['mount-site survey found an interior copper-feasible site'] if survey['interior_regions_feasible_with_stitch_removal_only'] else [])
    return screen, thermal, receipt, failures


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
    ap.add_argument('--b20', type=Path, default=DEFAULT_B20)
    ap.add_argument('--b20-contract', type=Path, default=DEFAULT_B20_CONTRACT, help='B20 mechanical contract (Board P stack transform)')
    ap.add_argument('--board-p', type=Path, default=DEFAULT_BOARD_P)
    ap.add_argument('--thermal', type=Path, default=DEFAULT_THERMAL)
    ap.add_argument('--leg-spec', type=Path, default=DEFAULT_LEG_SPEC)
    ap.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    ap.add_argument('--check', action='store_true', help='regenerate into a temporary directory and byte-compare; write nothing')
    args = ap.parse_args()
    for name in ('contract', 'b20', 'b20_contract', 'board_p', 'thermal', 'leg_spec', 'output'):
        setattr(args, name, getattr(args, name).resolve())
    label_root = rel(args.output)
    if args.check:
        with tempfile.TemporaryDirectory(prefix='pd20-cooler-check-') as tmp:
            screen, _, _, failures = generate(args, Path(tmp), label_root)
            drift = compare(Path(tmp), args.output)
        if drift:
            print('PD20 cooler outputs DRIFT:\n  ' + '\n  '.join(drift))
            return 1
        print(f'PD20 cooler outputs reproduce byte-for-byte ({label_root}); screen {screen["status"]}; failures {failures}')
        return 0 if not failures else 2
    remove_previous_outputs(args.output, label_root)
    screen, thermal, receipt, failures = generate(args, args.output, label_root)
    print(json.dumps({'status': screen['status'], 'failures': failures, 'plate_area_mm2': screen['plate']['net_area_mm2'],
                      'plate_mass_g': screen['plate']['nominal_mass_g'], 'outputs': len(receipt['outputs']) + 1}, indent=2))
    return 0 if not failures else 2


if __name__ == '__main__':
    sys.exit(main())
