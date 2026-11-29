#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["cadquery==2.6.1", "cadquery-ocp==7.8.1.1.post1", "trimesh==4.8.3", "numpy==2.2.6"]
# ///
"""PD20 corner support: the PD15 adhesive leg body with the same untapped M3 aperture, 7.0 mm deep.

    uv run 3dp-files/pd20-corner-support/generate.py           # write generated/
    uv run 3dp-files/pd20-corner-support/generate.py --check   # regenerate to a temp dir and byte-compare

The aperture is the exact 27-vertex polygon recorded in ../adhesive-leg/reference-bore.json (extruded straight, no
threads, no chamfer, no circular substitute). Only the blind depth differs from the PD15 leg (4.5 mm), because the
PD20-Cooler-A1 corner stack needs more screw length. The PD15 leg files are read, never changed. A deeper bore than the
tested 4.5 mm through-depth is a project choice; print, grip and retention are physically unmeasured.
"""
import argparse
import filecmp
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import tempfile

import cadquery as cq
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEC = HERE / 'spec.json'
DATE = '2026-11-29'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load():
    spec = json.loads(SPEC.read_text())
    ref_path = ROOT / spec['screw_bore']['aperture_reference']
    reference = json.loads(ref_path.read_text())
    if sha(ref_path) != spec['screw_bore']['aperture_reference_sha256']:
        raise SystemExit('Aperture reference changed; review before regenerating')
    profile = reference['selected_profile']['centered_vertices_xy_mm']
    if len(profile) != 27 or reference['tested_source_geometry']['threads_modeled']:
        raise SystemExit('Unexpected aperture profile')
    return spec, profile


def build(spec, profile):
    height, base, pole, bore = spec['seat_height_mm'], spec['base'], spec['pole'], spec['screw_bore']
    t = base['thickness_mm']
    foot = cq.Workplane('XY').rect(base['width_mm'], base['depth_mm']).extrude(t).edges('|Z').fillet(base['corner_radius_mm']).val()
    stem = cq.Workplane('XY').workplane(offset=t).circle(pole['diameter_mm'] / 2).extrude(height - t).val()
    body = foot.fuse(stem).clean()
    root = [e for e in body.Edges() if e.geomType() == 'CIRCLE' and abs(e.Center().z - t) < 1e-6
            and abs(e.Length() - math.pi * pole['diameter_mm']) < 1e-6]
    assert len(root) == 1, 'Ambiguous pole/base junction'
    body = body.fillet(pole['root_fillet_radius_mm'], root)
    depth = bore['total_blind_depth_mm']
    grip = cq.Workplane('XY').polyline(profile).close().extrude(depth + .1).translate((0, 0, height - depth)).val()
    leg = body.cut(grip).clean()
    assert leg.isValid() and len(leg.Solids()) == 1
    return leg


def export_step(shape, path):
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / 'part.step'
        cq.exporters.export(shape, str(t))
        text = t.read_text()
    text, n = re.subn(r"FILE_NAME\('[^']*','[^']*'", f"FILE_NAME('{Path(path).name}','{DATE}T00:00:00'", text, count=1)
    assert n == 1
    Path(path).write_text(text)


def generate(out):
    spec, profile = load()
    leg = build(spec, profile)
    out.mkdir(parents=True, exist_ok=True)
    stl = out / 'pd20-corner-support-18mm-m3-7mm-bore.stl'
    cq.exporters.export(leg, str(stl), tolerance=.01, angularTolerance=.08)
    export_step(leg, out / 'pd20-corner-support-18mm-m3-7mm-bore.step')
    mesh = trimesh.load(stl)
    bb = leg.BoundingBox()
    # Bore floor: probe the solid along the axis just below and above the floor plane.
    floor_z = spec['seat_height_mm'] - spec['screw_bore']['total_blind_depth_mm']
    inside = lambda z: leg.isInside(cq.Vector(0, 0, z), 1e-4)
    report = {
        'schema_version': 1, 'status': 'PASS', 'part': spec['name'],
        'cad_valid': leg.isValid(), 'solids': len(leg.Solids()), 'cad_volume_mm3': round(leg.Volume(), 6),
        'bounds_mm': [round(v, 6) for v in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)],
        'stl': {'watertight': bool(mesh.is_watertight), 'triangles': int(len(mesh.faces)), 'volume_mm3': round(float(mesh.volume), 3)},
        'bore': {'aperture_vertices': len(profile), 'blind_depth_mm': spec['screw_bore']['total_blind_depth_mm'],
                 'floor_z_mm': floor_z, 'open_above_floor': not inside(floor_z + .05), 'solid_below_floor': inside(floor_z - .05),
                 'open_at_seat': not inside(spec['seat_height_mm'] - .05)},
        'source_sha256': {p.name: sha(p) for p in (Path(__file__), SPEC)} | {spec['screw_bore']['aperture_reference']: spec['screw_bore']['aperture_reference_sha256']},
        'limits': 'Geometry only. The 7.0 mm depth extends a 4.5 mm aperture that the user tested; print, M3 grip and retention are NOT RUN.',
    }
    assert report['bore']['open_above_floor'] and report['bore']['solid_below_floor'] and report['bore']['open_at_seat'] and mesh.is_watertight
    (out / 'mesh-check.json').write_text(json.dumps(report, indent=2) + '\n')
    files = sorted(p for p in out.iterdir() if p.is_file() and p.name != 'manifest.json')
    manifest = {'schema_version': 1, 'date_jst': DATE, 'artifact_sha256': {p.name: sha(p) for p in files},
                'source_sha256': report['source_sha256']}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    out = HERE / 'generated'
    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            generate(Path(tmp))
            drift = [p.name for p in Path(tmp).iterdir() if not (out / p.name).is_file() or not filecmp.cmp(p, out / p.name, shallow=False)]
        if drift:
            print('PD20 corner support DRIFT: ' + ', '.join(sorted(drift)))
            return 1
        print('PD20 corner support outputs reproduce byte-for-byte')
        return 0
    print(json.dumps(generate(out), indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
