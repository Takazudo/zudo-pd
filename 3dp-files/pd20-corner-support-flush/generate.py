#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["cadquery==2.6.1", "cadquery-ocp==7.8.1.1.post1", "trimesh==4.8.3", "numpy==2.2.6"]
# ///
"""PD20 corner support with a flush base: the PD20 corner support with its base moved under the board.

    uv run 3dp-files/pd20-corner-support-flush/generate.py           # write generated/
    uv run 3dp-files/pd20-corner-support-flush/generate.py --check   # regenerate to a temp dir and byte-compare

Seat height, base size, pole, aperture and blind depth are read from ../pd20-corner-support/spec.json (hash-bound) and
are not restated here. Only the base position differs: it is offset so that two adjacent base edges are 4 mm from the
pole axis, the edge distance of B20's corner holes H4-H7. Installed at a corner, the base ends at the board outline, so
no support stands beyond the board edge. The centred support files are read, never changed. Geometry only; print,
adhesion, grip and retention are physically unmeasured.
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
import trimesh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEC = HERE / 'spec.json'
DATE = '2026-11-30'
STEM = 'pd20-corner-support-flush-18mm-m3-7mm-bore'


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
    return spec, parent, profile


def footprint(spec, parent):
    """(xmin, ymin, xmax, ymax) of the base, pole axis at the origin."""
    base, (ox, oy) = parent['base'], spec['base_offset_mm']
    w, d = base['width_mm'], base['depth_mm']
    box = (ox - w / 2, oy - d / 2, ox + w / 2, oy + d / 2)
    edge = spec['pole_axis_to_flush_edge_mm']
    assert abs(box[0] + edge) < 1e-9 and abs(box[1] + edge) < 1e-9, 'Flush edges must sit at the corner-hole edge distance'
    assert edge > parent['pole']['diameter_mm'] / 2, 'Pole would break through the flush base edge'
    return box


def build(spec, parent, profile):
    height, base, pole, bore = parent['seat_height_mm'], parent['base'], parent['pole'], parent['screw_bore']
    t, r = base['thickness_mm'], pole['diameter_mm'] / 2
    x0, y0, x1, y1 = footprint(spec, parent)
    cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    # A wide slab gives the root fillet a full circular edge; the base outline then clips slab and fillet together.
    reach = r + pole['root_fillet_radius_mm'] + 1
    slab = cq.Workplane('XY').rect(2 * (reach + max(abs(x0), abs(x1))), 2 * (reach + max(abs(y0), abs(y1)))).extrude(t).val()
    stem = cq.Workplane('XY').workplane(offset=t).circle(r).extrude(height - t).val()
    body = slab.fuse(stem).clean()
    root = [e for e in body.Edges() if e.geomType() == 'CIRCLE' and abs(e.Center().z - t) < 1e-6
            and abs(e.Length() - 2 * math.pi * r) < 1e-6]
    assert len(root) == 1, 'Ambiguous pole/base junction'
    body = body.fillet(pole['root_fillet_radius_mm'], root)
    outline = (cq.Workplane('XY').center(cx, cy).rect(w, d).extrude(height).edges('|Z')
               .fillet(base['corner_radius_mm']).val())
    body = body.intersect(outline).clean()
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
    spec, parent, profile = load()
    leg = build(spec, parent, profile)
    out.mkdir(parents=True, exist_ok=True)
    stl = out / f'{STEM}.stl'
    cq.exporters.export(leg, str(stl), tolerance=.01, angularTolerance=.08)
    export_step(leg, out / f'{STEM}.step')
    mesh = trimesh.load(stl)
    x0, y0, x1, y1 = footprint(spec, parent)
    height, t = parent['seat_height_mm'], parent['base']['thickness_mm']
    r = parent['pole']['diameter_mm'] / 2
    floor_z = height - parent['screw_bore']['total_blind_depth_mm']
    inside = lambda x, y, z: leg.isInside(cq.Vector(x, y, z), 1e-4)
    bounds = [round(float(v), 6) for v in mesh.bounds.reshape(-1)]  # STL vertices; the OCC box is padded
    report = {
        'schema_version': 1, 'status': 'PASS', 'part': spec['name'],
        'cad_valid': leg.isValid(), 'solids': len(leg.Solids()), 'cad_volume_mm3': round(leg.Volume(), 6),
        'stl_bounds_mm': bounds,
        'flush': {'base_footprint_mm': [x0, y0, x1, y1],
                  'bounds_match_footprint': all(abs(a - b) < 1e-3 for a, b in zip(bounds[:2] + bounds[3:5], (x0, y0, x1, y1))),
                  'pole_axis_to_flush_edge_mm': spec['pole_axis_to_flush_edge_mm'],
                  'pole_to_flush_edge_wall_mm': round(spec['pole_axis_to_flush_edge_mm'] - r, 6),
                  'base_solid_between_pole_and_flush_edge': inside(-(r + (-x0 - r) / 2), 0, t / 2) and inside(0, -(r + (-y0 - r) / 2), t / 2),
                  'nothing_beyond_flush_edges_above_base': not inside(x0 - .05, 0, t + 1) and not inside(0, y0 - .05, t + 1),
                  'pole_full_at_seat': all(inside((r - .05) * math.cos(a), (r - .05) * math.sin(a), height - 8)
                                           for a in (i * math.pi / 8 for i in range(16)))},
        'stl': {'watertight': bool(mesh.is_watertight), 'triangles': int(len(mesh.faces)), 'volume_mm3': round(float(mesh.volume), 3)},
        'bore': {'aperture_vertices': len(profile), 'blind_depth_mm': parent['screw_bore']['total_blind_depth_mm'],
                 'floor_z_mm': floor_z, 'open_above_floor': not inside(0, 0, floor_z + .05),
                 'solid_below_floor': inside(0, 0, floor_z - .05), 'open_at_seat': not inside(0, 0, height - .05)},
        'source_sha256': {p.name: sha(p) for p in (Path(__file__), SPEC)}
        | {spec['derived_from']['spec']: spec['derived_from']['sha256'],
           parent['screw_bore']['aperture_reference']: parent['screw_bore']['aperture_reference_sha256']},
        'limits': 'Geometry only. The root fillet is clipped at the two flush edges. Print, adhesion, strength under plug '
                  'forces, M3 grip and retention are NOT RUN.',
    }
    flush, bore = report['flush'], report['bore']
    assert all(v for k, v in flush.items() if isinstance(v, bool)), flush
    assert bore['open_above_floor'] and bore['solid_below_floor'] and bore['open_at_seat'] and mesh.is_watertight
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
            print('PD20 flush corner support DRIFT: ' + ', '.join(sorted(drift)))
            return 1
        print('PD20 flush corner support outputs reproduce byte-for-byte')
        return 0
    print(json.dumps(generate(out), indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
