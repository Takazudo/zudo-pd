#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["cadquery==2.6.1", "cadquery-ocp==7.8.1.1.post1", "trimesh==4.8.3", "numpy==2.2.6"]
# ///
"""PD20 case-floor fixing: a floor spacer and a retaining cap for each B20 corner hole.

    uv run 3dp-files/pd20-case-floor-fixing/generate.py                       # write generated/ (3.2 mm spacer)
    uv run 3dp-files/pd20-case-floor-fixing/generate.py --check               # regenerate and byte-compare
    uv run 3dp-files/pd20-case-floor-fixing/generate.py --height 2.4 --out tmp/floor-spacer-2.4

The screw enters from outside the enclosure floor, passes the spacer, the cooling plate, the PEEK stop and B20, and
threads into the cap on B20's component face. The spacer height is the compressed thickness of the case pad. The
aperture, pole diameter and bore depth are read from ../pd20-corner-support/spec.json and the plate hole and washer
diameters from the cooler contract. Geometry only; nothing is printed, fitted or measured.
"""
import argparse
import filecmp
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

import cadquery as cq
import trimesh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEC = HERE / 'spec.json'
COOLER = ROOT / 'boards/board-b20-draft/cooling/mechanical.json'
DATE = '2026-11-30'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load():
    spec = json.loads(SPEC.read_text())
    parent_path = ROOT / spec['derived_from']['spec']
    if sha(parent_path) != spec['derived_from']['sha256']:
        raise SystemExit('Centred PD20 corner support spec changed; review before regenerating')
    parent = json.loads(parent_path.read_text())
    ref_path = ROOT / parent['screw_bore']['aperture_reference']
    if sha(ref_path) != parent['screw_bore']['aperture_reference_sha256']:
        raise SystemExit('Aperture reference changed; review before regenerating')
    reference = json.loads(ref_path.read_text())
    profile = reference['selected_profile']['centered_vertices_xy_mm']
    if len(profile) != 27 or reference['tested_source_geometry']['threads_modeled']:
        raise SystemExit('Unexpected aperture profile')
    cooler = json.loads(COOLER.read_text())
    s, c = spec['floor_spacer'], spec['retaining_cap']
    if s['bore_diameter_mm'] != cooler['plate']['mount_hole_diameter'] or s['outer_diameter_mm'] != cooler['mount']['washer_od']:
        raise SystemExit('Floor spacer no longer matches the plate hole or the washer seat of the cooler contract')
    if s['outer_diameter_mm'] != parent['pole']['diameter_mm']:
        raise SystemExit('Spacer and cap must keep the pole diameter: a wider part would stand beyond the board edge')
    if c['length_mm'] - parent['screw_bore']['total_blind_depth_mm'] < c['minimum_closed_end_mm'] - 1e-9:
        raise SystemExit('Retaining cap closed end is thinner than its minimum')
    return spec, parent, profile


def export(shape, out, name):
    stl = out / f'{name}.stl'
    cq.exporters.export(shape, str(stl), tolerance=.01, angularTolerance=.08)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / 'part.step'
        cq.exporters.export(shape, str(t))
        text = t.read_text()
    text, n = re.subn(r"FILE_NAME\('[^']*','[^']*'", f"FILE_NAME('{name}.step','{DATE}T00:00:00'", text, count=1)
    assert n == 1
    (out / f'{name}.step').write_text(text)
    mesh = trimesh.load(stl)
    assert mesh.is_watertight and shape.isValid() and len(shape.Solids()) == 1
    return {'file': stl.name, 'cad_volume_mm3': round(shape.Volume(), 6), 'stl_bounds_mm': [round(float(v), 6) for v in mesh.bounds.reshape(-1)],
            'watertight': bool(mesh.is_watertight), 'triangles': int(len(mesh.faces))}


def generate(out, height=None):
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)
        report = build(stage, height)
        out.mkdir(exist_ok=True)
        # Publish the manifest only after every validated artifact is in place.
        for path in sorted(stage.iterdir(), key=lambda path: path.name == 'manifest.json'):
            path.replace(out / path.name)
    return report


def build(out, height):
    spec, parent, profile = load()
    s, c = spec['floor_spacer'], spec['retaining_cap']
    reference = s['height_mm']
    height = reference if height is None else height
    if not 1.0 <= height <= 10.0:
        raise SystemExit('Spacer height outside 1.0 to 10.0 mm')
    r, bore, depth, length = s['outer_diameter_mm'] / 2, s['bore_diameter_mm'] / 2, parent['screw_bore']['total_blind_depth_mm'], c['length_mm']
    spacer = cq.Workplane('XY').circle(r).circle(bore).extrude(height).val()
    column = cq.Workplane('XY').circle(r).extrude(length).val()
    cap = column.cut(cq.Workplane('XY').polyline(profile).close().extrude(depth + .1).translate((0, 0, length - depth)).val()).clean()
    out.mkdir(parents=True, exist_ok=True)
    inside = lambda shape, z, x=0.0: shape.isInside(cq.Vector(x, 0, z), 1e-4)
    report = {
        'schema_version': 1, 'status': 'PASS', 'part': spec['name'],
        'floor_spacer': {'height_mm': height, 'is_reference_height': height == reference, 'outer_diameter_mm': 2 * r, 'bore_diameter_mm': 2 * bore,
                         'bore_open': not inside(spacer, height / 2), 'wall_solid': inside(spacer, height / 2, (r + bore) / 2),
                         **export(spacer, out, f'pd20-floor-spacer-{height:g}mm-m3')},
        'retaining_cap': {'length_mm': length, 'blind_depth_mm': depth, 'closed_end_mm': round(length - depth, 6), 'aperture_vertices': len(profile),
                          'open_at_seat': not inside(cap, length - .05), 'open_above_floor': not inside(cap, length - depth + .05),
                          'solid_below_floor': inside(cap, length - depth - .05), **export(cap, out, f'pd20-retaining-cap-{length:g}mm-m3')},
        'source_sha256': {p.name: sha(p) for p in (Path(__file__), SPEC)}
        | {spec['derived_from']['spec']: spec['derived_from']['sha256'],
           parent['screw_bore']['aperture_reference']: parent['screw_bore']['aperture_reference_sha256'],
           COOLER.relative_to(ROOT).as_posix(): sha(COOLER)},
        'limits': 'Geometry only. Print, M3 grip, creep, insulation, strength under plug forces and fit are NOT RUN.',
    }
    for part, checks in (
        ('floor_spacer', ('bore_open', 'wall_solid', 'watertight')),
        ('retaining_cap', ('open_at_seat', 'open_above_floor', 'solid_below_floor', 'watertight')),
    ):
        for check in checks:
            if not report[part][check]:
                raise ValueError(f'{part}.{check} failed')
    (out / 'mesh-check.json').write_text(json.dumps(report, indent=2) + '\n')
    files = sorted(p for p in out.iterdir() if p.is_file() and p.name != 'manifest.json')
    (out / 'manifest.json').write_text(json.dumps({'schema_version': 1, 'date_jst': DATE, 'spacer_height_mm': height,
                                                   'artifact_sha256': {p.name: sha(p) for p in files}, 'source_sha256': report['source_sha256']}, indent=2) + '\n')
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true', help='byte-compare the committed reference outputs')
    ap.add_argument('--height', type=float, help='spacer height in mm for another pad; requires --out')
    ap.add_argument('--out', type=Path, help='output directory for another height')
    args = ap.parse_args()
    committed = HERE / 'generated'
    if args.height is not None or args.out is not None:
        if args.check or args.height is None or args.out is None:
            ap.error('--height and --out go together and exclude --check')
        if args.out.resolve() == committed.resolve():
            ap.error('another height must not replace the committed reference outputs')
        print(json.dumps(generate(args.out, args.height), indent=2))
        return 0
    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            generate(Path(tmp))
            made = {p.name for p in Path(tmp).iterdir()}
            drift = [n for n in made if not (committed / n).is_file() or not filecmp.cmp(Path(tmp) / n, committed / n, shallow=False)]
            drift += [p.name for p in committed.iterdir() if p.name not in made]
        if drift:
            print('PD20 case-floor fixing DRIFT: ' + ', '.join(sorted(drift)))
            return 1
        print('PD20 case-floor fixing reference outputs reproduce byte-for-byte')
        return 0
    print(json.dumps(generate(committed), indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
