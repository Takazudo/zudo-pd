#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["cadquery==2.6.1", "cadquery-ocp==7.8.1.1.post1", "trimesh==4.8.3", "numpy==2.2.6"]
# ///
"""PD20 screw-down standoff: a plain column with the untapped M3 aperture at both ends; its length is a parameter.

    uv run 3dp-files/pd20-standoff-screw-down/generate.py                      # write generated/ (reference length)
    uv run 3dp-files/pd20-standoff-screw-down/generate.py --check              # regenerate and byte-compare
    uv run 3dp-files/pd20-standoff-screw-down/generate.py --length 24.5 --out tmp/standoff-24.5

One screw enters at the B20 corner hole (the PD20-Cooler-A1 corner stack) and one enters at the far end through the host
board. Pole diameter, aperture and the B20-end bore depth are read from ../pd20-corner-support/spec.json (hash-bound).
A solid web separates the two bores, so the part stays an insulator between the two screws. A host length is written to
its own directory with --length and --out; it never replaces the committed reference outputs. Geometry only; print, grip
and strength are physically unmeasured.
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
DATE = '2026-11-30'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stem(length):
    return f'pd20-standoff-screw-down-{length:g}mm-m3'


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
    if spec['host_end']['seat_diameter_mm'] != parent['pole']['diameter_mm']:
        raise SystemExit('Host seat must equal the pole diameter: a wider seat would stand beyond the board edge')
    return spec, parent, profile


def minimum_length(spec, parent):
    return parent['screw_bore']['total_blind_depth_mm'] + spec['host_end']['blind_bore_depth_mm'] + spec['length']['minimum_solid_web_mm']


def build(spec, parent, profile, length):
    low = minimum_length(spec, parent)
    if length < low - 1e-9:
        raise SystemExit(f'Length {length:g} mm is under the {low:g} mm minimum (two bores plus the solid web)')
    r = parent['pole']['diameter_mm'] / 2
    top, bottom = parent['screw_bore']['total_blind_depth_mm'], spec['host_end']['blind_bore_depth_mm']
    column = cq.Workplane('XY').circle(r).extrude(length).val()
    b20_bore = cq.Workplane('XY').polyline(profile).close().extrude(top + .1).translate((0, 0, length - top)).val()
    host_bore = cq.Workplane('XY').polyline(profile).close().extrude(bottom + .1).translate((0, 0, -.1)).val()
    part = column.cut(b20_bore).cut(host_bore).clean()
    assert part.isValid() and len(part.Solids()) == 1
    return part


def export_step(shape, path):
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / 'part.step'
        cq.exporters.export(shape, str(t))
        text = t.read_text()
    text, n = re.subn(r"FILE_NAME\('[^']*','[^']*'", f"FILE_NAME('{Path(path).name}','{DATE}T00:00:00'", text, count=1)
    assert n == 1
    Path(path).write_text(text)


def generate(out, length=None):
    spec, parent, profile = load()
    reference = spec['length']['reference_length_mm']
    length = reference if length is None else length
    part = build(spec, parent, profile, length)
    out.mkdir(parents=True, exist_ok=True)
    stl = out / f'{stem(length)}.stl'
    cq.exporters.export(part, str(stl), tolerance=.01, angularTolerance=.08)
    export_step(part, out / f'{stem(length)}.step')
    mesh = trimesh.load(stl)
    r = parent['pole']['diameter_mm'] / 2
    top, bottom = parent['screw_bore']['total_blind_depth_mm'], spec['host_end']['blind_bore_depth_mm']
    inside = lambda z, x=0.0: part.isInside(cq.Vector(x, 0, z), 1e-4)
    report = {
        'schema_version': 1, 'status': 'PASS', 'part': spec['name'],
        'length_mm': length, 'is_reference_length': length == reference, 'minimum_length_mm': minimum_length(spec, parent),
        'cad_valid': part.isValid(), 'solids': len(part.Solids()), 'cad_volume_mm3': round(part.Volume(), 6),
        'stl_bounds_mm': [round(float(v), 6) for v in mesh.bounds.reshape(-1)],
        'stl': {'watertight': bool(mesh.is_watertight), 'triangles': int(len(mesh.faces)), 'volume_mm3': round(float(mesh.volume), 3)},
        'b20_end_bore': {'aperture_vertices': len(profile), 'blind_depth_mm': top, 'floor_z_mm': length - top,
                         'open_at_seat': not inside(length - .05), 'open_above_floor': not inside(length - top + .05),
                         'solid_below_floor': inside(length - top - .05)},
        'host_end_bore': {'aperture_vertices': len(profile), 'blind_depth_mm': bottom, 'floor_z_mm': bottom,
                          'open_at_seat': not inside(.05), 'open_below_floor': not inside(bottom - .05),
                          'solid_above_floor': inside(bottom + .05)},
        'solid_web_mm': round(length - top - bottom, 6),
        'web_solid_at_midpoint': inside(bottom + (length - top - bottom) / 2),
        'column_radius_mm': r,
        'column_full_at_both_seats': inside(.05, r - .05) and inside(length - .05, r - .05) and not inside(length / 2, r + .05),
        'source_sha256': {p.name: sha(p) for p in (Path(__file__), SPEC)}
        | {spec['derived_from']['spec']: spec['derived_from']['sha256'],
           parent['screw_bore']['aperture_reference']: parent['screw_bore']['aperture_reference_sha256']},
        'limits': 'Geometry only. Print, M3 grip at either end (the host-end bore opens on the bed), strength under plug '
                  'forces and fit are NOT RUN.',
    }
    a, b = report['b20_end_bore'], report['host_end_bore']
    assert all(v for v in (*a.values(), *b.values()) if isinstance(v, bool))
    assert report['web_solid_at_midpoint'] and report['column_full_at_both_seats'] and mesh.is_watertight
    assert report['solid_web_mm'] >= spec['length']['minimum_solid_web_mm'] - 1e-9
    (out / 'mesh-check.json').write_text(json.dumps(report, indent=2) + '\n')
    files = sorted(p for p in out.iterdir() if p.is_file() and p.name != 'manifest.json')
    manifest = {'schema_version': 1, 'date_jst': DATE, 'length_mm': length,
                'artifact_sha256': {p.name: sha(p) for p in files}, 'source_sha256': report['source_sha256']}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true', help='byte-compare the committed reference outputs')
    ap.add_argument('--length', type=float, help='host length in mm; requires --out')
    ap.add_argument('--out', type=Path, help='output directory for a host length')
    args = ap.parse_args()
    committed = HERE / 'generated'
    if args.length is not None or args.out is not None:
        if args.check or args.length is None or args.out is None:
            ap.error('--length and --out go together and exclude --check')
        if args.out.resolve() == committed.resolve():
            ap.error('a host length must not replace the committed reference outputs')
        print(json.dumps(generate(args.out, args.length), indent=2))
        return 0
    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            generate(Path(tmp))
            made = {p.name for p in Path(tmp).iterdir()}
            drift = [n for n in made if not (committed / n).is_file() or not filecmp.cmp(Path(tmp) / n, committed / n, shallow=False)]
            drift += [p.name for p in committed.iterdir() if p.name not in made]
        if drift:
            print('PD20 screw-down standoff DRIFT: ' + ', '.join(sorted(drift)))
            return 1
        print('PD20 screw-down standoff reference outputs reproduce byte-for-byte')
        return 0
    print(json.dumps(generate(committed), indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
