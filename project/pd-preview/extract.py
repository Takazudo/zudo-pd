#!/usr/bin/env python3
"""Extract the current PD15/PD20 boards for the offline browser assembly viewer.

Read-only, standard-library-only projection of KiCad source, retained public WRL
models and matching native assembly receipts. No manufacturing output is changed.
Run from any directory; --check compares deterministic output without writing.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
from pathlib import Path
import re

from kicad_pcb import read_board, outline_loops, polygon_area, rot, _arc_points

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUTPUT = HERE / 'view-data.json'
INVENTORY = '.claude/skills/component-spec-audit/references/inventory.json'
CONTRACT = 'boards/board-b/mechanical.json'
RECEIPTS = {
    'pd15': 'boards/board-b/assembly-preview-p15/verification.json',
    'pd20': 'boards/board-b20-draft/assembly-preview/verification.json',
}
BOARD_SPECS = [
    ('board-b', 'Board B · conversion', 'boards/board-b/board-b.kicad_pcb', 'pd15', 'board-b'),
    ('board-p15', 'P15 r1 · USB-C input', 'boards/board-p15/board-p15-draft.kicad_pcb', 'pd15', 'board-p'),
    ('board-b20-draft', 'B20 · conversion', 'boards/board-b20-draft/board-b20-draft.kicad_pcb', 'pd20', 'board-b20-draft'),
    ('board-p', 'Board P r3 · USB-C input', 'boards/board-p/board-p.kicad_pcb', 'pd20', 'board-p'),
]
VARIANTS = [
    {'id': 'pd15', 'title': 'zudo-pd 15', 'boardIds': ['board-b', 'board-p15']},
    {'id': 'pd20', 'title': 'zudo-pd 20', 'boardIds': ['board-b20-draft', 'board-p']},
]
NUMBER = r'[-+]?(?:\d*\.\d+|\d+)(?:[Ee][+-]?\d+)?'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def num(v):
    value = round(float(v), 6)
    return 0 if value == 0 else value


def fmt(v):
    return f'{num(v):g}'


def layers_of(names, copper):
    if '*.Cu' in names:
        return set(copper)
    if 'F&B.Cu' in names:
        return {'F.Cu', 'B.Cu'}
    return set(names).intersection(copper)


def pad_position(fp, pad):
    x, y = rot(pad.x, pad.y, fp.rot)
    return num(fp.x + x), num(fp.y + y)


def copper_svg(board, bounds):
    """Project source copper as SVG; coordinates remain native KiCad Y-down mm."""
    x0, y0, x1, y1 = bounds
    out = {layer: [] for layer in board.copper}
    for layer in board.copper:
        for polygon in board.zones.get(layer, []):
            coords = ' '.join(f'{fmt(x)},{fmt(y)}' for x, y in polygon)
            out[layer].append(f'<polygon points="{coords}"/>')
        for a, b, c, d, w in board.segments.get(layer, []):
            out[layer].append(f'<path d="M{fmt(a)} {fmt(b)}L{fmt(c)} {fmt(d)}" fill="none" stroke-width="{fmt(w)}"/>')
        for arc in board.arcs.get(layer, []):
            coords = ' '.join(f'{fmt(x)},{fmt(y)}' for x, y in _arc_points(*arc[:6], step_deg=5))
            out[layer].append(f'<polyline points="{coords}" fill="none" stroke-width="{fmt(arc[6])}"/>')
    for fp in board.footprints:
        for p in fp.pads:
            if p.kind == 'np_thru_hole':
                continue
            x, y = pad_position(fp, p)
            tx = f'translate({fmt(x)} {fmt(y)}) rotate({fmt(-p.angle)})'
            if p.shape == 'circle':
                shape = f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(p.w / 2)}"/>'
            else:
                radius = min(p.w, p.h) / 2 if p.shape == 'oval' else min(p.w, p.h) * p.rratio if p.shape == 'roundrect' else 0
                shape = (f'<rect transform="{tx}" x="{fmt(-p.w / 2)}" y="{fmt(-p.h / 2)}" '
                         f'width="{fmt(p.w)}" height="{fmt(p.h)}" rx="{fmt(radius)}"/>')
                if p.shape == 'custom' and p.poly:
                    coords = ' '.join(f'{fmt(a)},{fmt(b)}' for a, b in p.poly)
                    shape += f'<polygon transform="{tx}" points="{coords}"/>'
            for layer in layers_of(p.layers, board.copper):
                out[layer].append(shape)
    for x, y, size, drill, layers in board.vias:
        # Through vias are present on every copper layer between their endpoints.
        indices = [board.copper.index(x) for x in layers if x in board.copper]
        for layer in board.copper[min(indices):max(indices) + 1] if indices else []:
            out[layer].append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(size / 2)}"/>')
    return [{'layer': layer, 'svg':
             f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmt((x1-x0)*16)}" height="{fmt((y1-y0)*16)}" '
             f'viewBox="{fmt(x0)} {fmt(y0)} {fmt(x1-x0)} {fmt(y1-y0)}">'
             '<g fill="#d9b46b" stroke="#d9b46b" stroke-width="0" stroke-linecap="round" stroke-linejoin="round">'
             + ''.join(out[layer]) + '</g></svg>'} for layer in board.copper]


def wrl_vertices(source):
    """Read opaque retained WRL vertices for native-datum regression checking."""
    if re.search(r'\b(?:Inline|ImageTexture|MovieTexture|AudioClip|Transform)\s*\{', source):
        raise ValueError('External resources or nested WRL transforms need explicit support')
    vertices = []
    for block in re.split(r'\bShape\s*\{', source)[1:]:
        alpha = re.search(r'\btransparency\s+(' + NUMBER + r')', block)
        if alpha and float(alpha[1]) >= .99:
            continue
        coords = re.search(r'\bpoint\s*\[([^]]+)\]', block)
        indices = re.search(r'\bcoordIndex\s*\[([^]]+)\]', block)
        if not coords or not indices:
            continue
        numbers = [float(v) * 2.54 for v in re.findall(NUMBER, coords[1])]
        if len(numbers) % 3:
            raise ValueError('Malformed retained WRL coordinate array')
        points = [numbers[i:i+3] for i in range(0, len(numbers), 3)]
        used = {int(v) for v in re.findall(r'-?\d+', indices[1]) if int(v) >= 0}
        if not used or max(used) >= len(points):
            raise ValueError('Malformed retained WRL indices')
        vertices.extend(points[v] for v in sorted(used))
    if not vertices:
        raise ValueError('Retained model has no supported opaque mesh')
    return vertices


def model_world_vertices(vertices, model, footprint, thickness):
    """Native right-handed coordinates, prior to the board assembly transform.

    M = T(offset) Rz(-rz) Ry(-ry) Rx(-rx) S; the WRL vertices are already mm.
    Top: T(x,-y,+.04) Rz(fpAngle) M.
    Bottom: T(x,-y,-thickness-.04) Rz(fpAngle) Rx(180) M.
    """
    rx, ry, rz = (math.radians(-v) for v in model['rotation'])
    a = math.radians(footprint['rotation'])
    result = []
    for raw in vertices:
        x, y, z = [p*s for p, s in zip(raw, model['scale'])]
        y, z = y*math.cos(rx)-z*math.sin(rx), y*math.sin(rx)+z*math.cos(rx)
        x, z = x*math.cos(ry)+z*math.sin(ry), -x*math.sin(ry)+z*math.cos(ry)
        x, y = x*math.cos(rz)-y*math.sin(rz), x*math.sin(rz)+y*math.cos(rz)
        x, y, z = [p+o for p, o in zip((x, y, z), model['offset'])]
        if footprint['side'] == 'B.Cu':
            y, z = -y, -z-thickness-.04
        else:
            z += .04
        x, y = x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a)
        result.append([x+footprint['x'], y-footprint['y'], z])
    return result


def points_bounds(points):
    return [min(p[i] for p in points) for i in range(3)] + [max(p[i] for p in points) for i in range(3)]


def assemble_input_point(point):
    """Native right-handed input-board point into conversion-board coordinates."""
    x, y, z = point
    return [-y-.5, -x-12, 11.1-z]


def extract():
    inputs = {}
    def read_input(relative):
        path = ROOT / relative
        inputs[relative] = sha256(path)
        return path

    for relative in ('project/pd-preview/extract.py', 'project/pd-preview/kicad_pcb.py'):
        read_input(relative)
    inventory = json.loads(read_input(INVENTORY).read_text())
    identities = {(p['board'], p['refdes']): line for line in inventory['lines'] for p in line['placements']}
    contract = json.loads(read_input(CONTRACT).read_text())['pd_stack']
    if (contract['point_transform'] != 'P(x,y) -> B(y-0.5,x+12)' or
        contract['nominal_board_p_top_z_mm'] != 11.1 or contract['cad_rotation_axis'] != [1, -1, 0] or
        contract['cad_rotation_deg'] != 180):
        raise ValueError('The adopted stack transform changed; review the viewer transform')
    receipts = {key: json.loads(read_input(path).read_text()) for key, path in RECEIPTS.items()}
    models, boards = {}, []
    for bid, label, relative, variant, receipt_key in BOARD_SPECS:
        path = read_input(relative)
        receipt = receipts[variant]
        if inputs[relative] != receipt['pcb_sha256'][bid]:
            raise ValueError(f'{bid}: retained native receipt differs from the current board')
        native = receipt['native_step_datums'][receipt_key]
        board = read_board(path)
        thickness = native.get('modelled_thickness_mm', board.thickness)
        loops = sorted(outline_loops(board.edges), key=lambda x: -abs(polygon_area(x)))
        if not loops:
            raise ValueError(f'{bid}: missing board outline')
        outer = loops[0]
        bounds = [min(p[0] for p in outer), min(p[1] for p in outer), max(p[0] for p in outer), max(p[1] for p in outer)]
        footprints, holes = [], []
        for fp in sorted(board.footprints, key=lambda f: f.props.get('Reference', '')):
            ref = fp.props.get('Reference', '')
            identity = identities.get((bid, ref), {})
            row = {'ref': ref, 'value': fp.props.get('Value', ''), 'mpn': identity.get('mpn', fp.props.get('MPN', '')),
                   'manufacturer': identity.get('manufacturer', fp.props.get('Manufacturer', '')),
                   'lcsc': identity.get('lcsc', fp.props.get('LCSC', fp.props.get('LCSC Part', ''))),
                   'footprint': fp.lib, 'side': fp.side, 'x': fp.x, 'y': fp.y, 'rotation': fp.rot,
                   'dnp': 'dnp' in fp.attrs, 'models': [], 'bodyBounds': fp.fab or fp.court or fp.padbox,
                   'bodyBoundsSource': 'fab' if fp.fab else 'courtyard' if fp.court else 'pads' if fp.padbox else 'none',
                   'nativeBounds': native['component_bounds_mm'].get(ref), 'pads': []}
            if fp.side not in ('F.Cu', 'B.Cu'):
                raise ValueError(f'{bid}/{ref}: unsupported component side {fp.side}')
            for model in fp.models:
                if model['hidden']:
                    continue
                source = Path(model['path'].replace('${KIPRJMOD}', str(path.parent))).resolve()
                if source.suffix.lower() in ('.step', '.stp'):
                    source = source.with_suffix('.wrl')
                if source.suffix.lower() != '.wrl' or not source.is_relative_to(ROOT / 'footprints/kicad/zudo-pd.3dshapes'):
                    raise ValueError(f'{bid}/{ref}: unsupported/nonlocal model {source}')
                key, model_path = source.name, str(source.relative_to(ROOT))
                read_input(model_path)
                if receipt['model_sources_sha256'].get(model_path) != inputs[model_path]:
                    raise ValueError(f'{bid}/{ref}: retained native model hash does not match')
                if key not in models:
                    text = source.read_text()
                    wrl_vertices(text)  # Reject unsupported/offline-breaking constructs early.
                    models[key] = {'path': model_path, 'sha256': inputs[model_path], 'source': text,
                                   'description': 'Retained component CAD; illustrative geometry, not physical fit certification.'}
                row['models'].append({k: model[k] for k in ('offset', 'scale', 'rotation')} | {'key': key})
            for pad in fp.pads:
                x, y = pad_position(fp, pad)
                row['pads'].append({'number': pad.number, 'x': x, 'y': y, 'rotation': pad.angle,
                                    'width': pad.w, 'height': pad.h, 'shape': pad.shape, 'kind': pad.kind,
                                    'layers': pad.layers, 'drill': pad.drill, 'drillHeight': pad.drill_h})
                if pad.drill > 0:
                    holes.append({'x': x, 'y': y, 'diameter': min(pad.drill, pad.drill_h),
                                  'width': pad.drill, 'height': pad.drill_h, 'rotation': pad.angle,
                                  'plated': pad.kind != 'np_thru_hole', 'ref': ref})
            footprints.append(row)
        for x, y, size, drill, layers in board.vias:
            if drill > 0 and 'F.Cu' in layers and 'B.Cu' in layers:
                holes.append({'x': x, 'y': y, 'diameter': drill, 'width': drill, 'height': drill,
                              'rotation': 0, 'plated': True, 'ref': 'via'})
        holes.sort(key=lambda h: (h['x'], h['y'], h['width'], h['height'], h['ref']))
        is_input = bid in ('board-p15', 'board-p')
        boards.append({'id': bid, 'label': label, 'path': relative, 'sha256': inputs[relative],
                       'thickness': thickness, 'declaredThickness': board.thickness, 'modelSurfaceOffset': .04,
                       'outline': loops, 'bounds': bounds,
                       'transform': {'rotationAxis': [1, -1, 0] if is_input else [0, 0, 1],
                                     'rotationDegrees': 180 if is_input else 0,
                                     'translation': [-.5, -12, 11.1] if is_input else [0, 0, 0]},
                       'footprints': footprints, 'copper': copper_svg(board, bounds), 'holes': holes,
                       'counts': board.counts, 'nativeReceipt': RECEIPTS[variant]})
    return {'schemaVersion': 1, 'units': 'mm', 'coordinates': 'KiCad XY: +Y down; WRL/native XYZ: +Y up',
            'inputs': dict(sorted(inputs.items())), 'variants': VARIANTS, 'boards': boards,
            'models': dict(sorted(models.items())),
            'limits': ['Browser assembly review of current design sources; not received hardware or manufacturing output.',
                       'Component CAD remains illustrative. Printed legs, screws, wiring and source/cable are not included.',
                       'Nominal 11.1 mm front-plane spacing does not establish physical fit, clearance or electrical qualification.']}


def serialized(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Compare generated data without writing')
    args = parser.parse_args()
    text = serialized(extract())
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text() != text:
            raise SystemExit('PD preview data drift: run python3 project/pd-preview/extract.py')
        print('PD preview extraction is current.')
    else:
        OUTPUT.write_text(text)
        print(f'Wrote {OUTPUT.relative_to(ROOT)} ({len(text.encode()):,} bytes).')


if __name__ == '__main__':
    main()
