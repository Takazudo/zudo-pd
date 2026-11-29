#!/usr/bin/env python3
"""Extract the current PD15/PD20 boards for the offline browser assembly viewer.

Read-only, standard-library-only projection of KiCad source, retained public WRL
models and matching native assembly receipts. No manufacturing output is changed.
Run from any directory; --check compares deterministic output without writing.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import math
from pathlib import Path
import re
import struct

from kicad_pcb import read_board, outline_loops, polygon_area, rot, _arc_points

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUTPUT = HERE / 'view-data.json'
INVENTORY = '.claude/skills/component-spec-audit/references/inventory.json'
CONTRACT = 'boards/board-b/mechanical.json'
RECEIPTS = {
    # PD15-Cooler-A1 changed Board B; the earlier P15 receipt stays bound to its own hashes.
    'pd15': 'boards/board-b/assembly-preview-p15-a1/verification.json',
    'pd20': 'boards/board-b20-draft/assembly-preview/verification.json',
}
BOARD_SPECS = [
    ('board-b', 'Board B · conversion', 'boards/board-b/board-b.kicad_pcb', 'pd15', 'board-b'),
    ('board-p15', 'P15 r1 · USB-C input', 'boards/board-p15/board-p15-draft.kicad_pcb', 'pd15', 'board-p'),
    ('board-b20-draft', 'B20 · conversion', 'boards/board-b20-draft/board-b20-draft.kicad_pcb', 'pd20', 'board-b20-draft'),
    ('board-p', 'Board P r3 · USB-C input', 'boards/board-p/board-p.kicad_pcb', 'pd20', 'board-p'),
]
VARIANTS = [
    {'id': 'pd15', 'title': 'zudo-pd 15', 'boardIds': ['board-b', 'board-p15'], 'conversionBoardId': 'board-b'},
    {'id': 'pd20', 'title': 'zudo-pd 20', 'boardIds': ['board-b20-draft', 'board-p'], 'conversionBoardId': 'board-b20-draft'},
]
COOLER = 'boards/board-b/cooling/mechanical.json'
LEG_SPEC = '3dp-files/adhesive-leg/spec.json'
PLATE_STL = 'manufacturing/pd15-cooler/cad/PD15-plate-A1.stl'
PD20_COOLER = 'boards/board-b20-draft/cooling/mechanical.json'
PD20_PLATE_STL = 'manufacturing/pd20-cooler/cad/PD20-plate-A1.stl'
PD20_SUPPORT_SPEC = '3dp-files/pd20-corner-support/spec.json'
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


def read_binary_stl(data):
    """Index a binary STL without modifying it; returns exact float32 vertices and triangles."""
    if len(data) < 84:
        raise ValueError('Truncated binary STL')
    count = struct.unpack_from('<I', data, 80)[0]
    if count == 0 or len(data) != 84 + 50 * count:
        raise ValueError('Binary STL length does not match its triangle count')
    vertices, lookup, triangles = [], {}, []
    for i in range(count):
        values = struct.unpack_from('<12f', data, 84 + 50 * i)
        if not all(math.isfinite(v) for v in values):
            raise ValueError('Binary STL contains a non-finite value')
        triangle = []
        for k in range(3):
            point = values[3 + 3 * k:6 + 3 * k]
            if point not in lookup:
                lookup[point] = len(vertices)
                vertices.append(point)
            triangle.append(lookup[point])
        if len(set(triangle)) == 3:
            triangles.append(triangle)
    return vertices, triangles


def packed_mesh(vertices, triangles):
    index_type = 'uint16' if len(vertices) < 65536 else 'uint32'
    flat = [i for t in triangles for i in t]
    return {'vertexCount': len(vertices), 'triangleCount': len(triangles), 'indexType': index_type,
            'positions': base64.b64encode(struct.pack(f'<{3 * len(vertices)}f', *(c for v in vertices for c in v))).decode('ascii'),
            'indices': base64.b64encode(struct.pack(f'<{len(flat)}{"H" if index_type == "uint16" else "I"}', *flat)).decode('ascii')}


def unpack_mesh(mesh):
    """Inverse of packed_mesh, used by regression checks on the embedded data."""
    raw = base64.b64decode(mesh['positions'])
    numbers = struct.unpack(f'<{len(raw) // 4}f', raw)
    vertices = [numbers[i:i + 3] for i in range(0, len(numbers), 3)]
    raw = base64.b64decode(mesh['indices'])
    code, size = ('H', 2) if mesh['indexType'] == 'uint16' else ('I', 4)
    flat = struct.unpack(f'<{len(raw) // size}{code}', raw)
    return vertices, [flat[i:i + 3] for i in range(0, len(flat), 3)]


def installed_z(native_z, seat):
    """Installed display frame: Rx(180 deg) then +seat Z; returns the installed height."""
    return num(seat - native_z)


def installed_range(native, seat):
    return sorted(installed_z(z, seat) for z in native)


def cooler_accessories(read_input, board_b):
    """PD15-Cooler-A1 mechanical accessories in native Board B coordinates.

    Native frame: Board B front z=0, rear z=-thickness, X=Xpcb, Y=-Ypcb. Nominal,
    simplified geometry from the canonical contract; not electrical identities.
    """
    cooler = json.loads(read_input(COOLER).read_text(encoding='utf-8'))
    leg = json.loads(read_input(LEG_SPEC).read_text(encoding='utf-8'))
    plate_bytes = read_input(PLATE_STL).read_bytes()
    pcb, plate, pad, mount, stack = cooler['pcb'], cooler['plate'], cooler['pad'], cooler['mount'], cooler['installed_stack_mm']
    if cooler['revision'] != 'PD15-Cooler-A1' or cooler['scope']['product'] != 'PD15':
        raise ValueError('Unexpected cooler contract revision or product')
    if cooler['scope']['board_b'] != BOARD_SPECS[0][2] or cooler['scope']['input_module'] != BOARD_SPECS[1][2]:
        raise ValueError('Cooler contract no longer names the PD15 board pair')
    seat = cooler['installation_assumptions']['leg_seating_height']
    if (seat != leg['seat_height_mm'] or cooler['installation_assumptions']['component_face'] != 'DOWN'
            or cooler['installation_assumptions']['rear_face'] != 'UP'):
        raise ValueError('Installed leg seating or face orientation changed; review the display transform')
    thickness = pcb['thickness']
    if abs(thickness - board_b['thickness']) > 1e-9:
        raise ValueError('Cooler PCB thickness differs from Board B source thickness')
    rear = -thickness
    stop, front_washer = mount['custom_stop'], mount['front_washer']
    contact = rear - stop['height']
    plate_low = contact - plate['thickness']
    if [num(v) for v in stack['native_plate_translation']] != [plate['bounds'][0], -plate['bounds'][3], num(plate_low)]:
        raise ValueError('Contract plate translation disagrees with plate bounds and stop height')
    if num(contact) != stack['native_plate_contact_face_z']:
        raise ValueError('Contract plate contact face disagrees with the stop height')
    if not pad['installed_gap_min'] <= stop['height'] <= pad['installed_gap_max']:
        raise ValueError('Nominal stop height is outside the pad installed-gap window')
    head_low = front_washer['thickness']
    native = {
        'front_washer': [0, front_washer['thickness']],
        'screw_head': [head_low, head_low + mount['screw_head_height']],
        'screw_shaft': [head_low - mount['screw_length'], head_low],
        'stop_flange': [contact, rear],
        'stop_pilot': [rear, rear + stop['pilot_length']],
        'pad': [contact, rear],
        'plate': [plate_low, contact],
        'rear_washer': [plate_low - mount['washer_thickness'], plate_low],
        'nut': [plate_low - mount['washer_thickness'] - mount['nut_height'], plate_low - mount['washer_thickness']],
        'leg': [0, seat],
    }
    native = {key: [num(a), num(b)] for key, (a, b) in native.items()}
    expected_installed = {'pad_and_stop': stack['pad_and_stop'], 'plate': stack['plate'], 'rear_washer': stack['rear_washer'],
                          'nut': stack['nut'], 'screw_head': stack['screw_head'], 'front_washer': stack['front_washer'],
                          'screw_shaft': stack['screw_shaft']}
    derived = {'pad_and_stop': native['pad'], 'plate': native['plate'], 'rear_washer': native['rear_washer'],
               'nut': native['nut'], 'screw_head': native['screw_head'], 'front_washer': native['front_washer'],
               'screw_shaft': native['screw_shaft']}
    for key, value in expected_installed.items():
        if installed_range(derived[key], seat) != [num(v) for v in value]:
            raise ValueError(f'Derived installed {key} range disagrees with the cooler contract')
    if installed_range([0, rear], seat) != [stack['board_b_front'], stack['board_b_rear']]:
        raise ValueError('Board B installed faces disagree with the cooler contract')
    vertices, triangles = read_binary_stl(plate_bytes)
    width, height = plate['bounds'][2] - plate['bounds'][0], plate['bounds'][3] - plate['bounds'][1]
    cad_bounds = points_bounds(vertices)
    if max(abs(a - b) for a, b in zip(cad_bounds, [0, 0, 0, width, height, plate['thickness']])) > 1e-4:
        raise ValueError(f'Plate STL bounds {cad_bounds} differ from the contract plate profile')
    legs = leg['assembly']['corner_centers_pcb_mm']
    return {
        'revision': cooler['revision'], 'contract': COOLER, 'contractSha256': sha256(ROOT / COOLER),
        'status': 'Nominal simplified mechanical accessories; not electrical components, fit, insulation or thermal proof.',
        'installed': {'description': 'Rx(180 deg) about X, then +Z seat height; Board B component face down, rear plate up.',
                      'rotationXDegrees': 180, 'translationZ': seat, 'boardBFront': stack['board_b_front'],
                      'boardBRear': stack['board_b_rear'], 'p15Substrate': stack['p15_substrate']},
        'nativeZ': native,
        'plate': {'path': PLATE_STL, 'sha256': sha256(ROOT / PLATE_STL), 'material': plate['material'],
                  'electricalState': plate['electrical_state'], 'finish': plate['finish'], 'thickness': plate['thickness'],
                  'profileBounds': plate['bounds'], 'cadBounds': [num(v) for v in cad_bounds],
                  'cadFrame': 'Xcad=X-8, Ycad=84-Y; +Z face z=3 contacts the PCB-facing pads and stops',
                  'nativeTranslation': [num(v) for v in stack['native_plate_translation']], 'contactFaceZ': num(contact),
                  'mesh': packed_mesh(vertices, triangles)},
        'pads': [{'id': p['id'], 'device': p['device'], 'net': p['net'], 'center': p['center'], 'size': pad['cut_size'],
                  'shownThickness': num(stop['height']), 'freeThickness': pad['nominal_thickness']} for p in pad['patches']],
        'padProduct': f"{pad['manufacturer']} {pad['product']}",
        'padNote': f"Shown at the {stop['height']:.2f} mm nominal stop gap; {fmt(pad['nominal_thickness'])} mm free thickness. Compression is not simulated.",
        'noPadDevices': {'U3': pad['U3']},
        'mounts': [{'ref': h['ref'], 'x': h['xy'][0], 'y': h['xy'][1]} for h in cooler['holes']],
        'hardware': {
            'screw': {'part': mount['screw'], 'headDiameter': mount['screw_head_diameter'], 'headHeight': mount['screw_head_height'],
                      'shankDiameter': 2.0, 'length': mount['screw_length']},
            'frontWasher': {'part': front_washer['part'], 'od': front_washer['od'], 'bore': front_washer['bore'],
                            'thickness': front_washer['thickness']},
            'stop': {'part': stop['part'], 'flangeOd': stop['flange_od'], 'bore': stop['bore'], 'height': stop['height'],
                     'pilotOd': stop['pilot_od'], 'pilotLength': stop['pilot_length']},
            'rearWasher': {'part': mount['washer'], 'od': mount['washer_od'], 'bore': mount['washer_id'],
                           'thickness': mount['washer_thickness']},
            'nut': {'part': mount['nut'], 'acrossFlats': mount['nut_across_flats'], 'height': mount['nut_height'], 'bore': 2.0},
            'material': mount['all_materials'],
        },
        'legs': {'source': LEG_SPEC, 'sha256': sha256(ROOT / LEG_SPEC), 'name': leg['name'], 'seatHeight': leg['seat_height_mm'],
                 'base': [leg['base']['width_mm'], leg['base']['depth_mm'], leg['base']['thickness_mm']],
                 'baseCornerRadius': leg['base']['corner_radius_mm'], 'poleDiameter': leg['pole']['diameter_mm'],
                 'positions': [{'ref': ref, 'x': xy[0], 'y': xy[1]} for ref, xy in sorted(legs.items())]},
        'limits': ['Accessory geometry is nominal and simplified from the cooler contract; it is not a fit, insulation, retention or thermal proof.',
                   'Thermal pads are drawn at the nominal stop gap without simulated deformation.',
                   'Temporary alignment gauges are removed before installation and are not shown.'],
    }


def pd20_cooler_accessories(read_input, b20):
    """PD20-Cooler-A1 accessories in native B20 coordinates (front z=0, rear z=-thickness, X=Xpcb, Y=-Ypcb).

    Read only from the PD20 contract and its own plate STL; no PD15 cooler input is used.
    The corner screws are shared with the printed supports, so supports stand at the contract mounts.
    """
    cooler = json.loads(read_input(PD20_COOLER).read_text(encoding='utf-8'))
    leg = json.loads(read_input(PD20_SUPPORT_SPEC).read_text(encoding='utf-8'))
    if leg.get('product') != 'PD20':
        raise ValueError('PD20 corner support spec is not the PD20 support')
    plate_bytes = read_input(PD20_PLATE_STL).read_bytes()
    pcb, plate, pad, mount, stack = cooler['pcb'], cooler['plate'], cooler['pad'], cooler['mount'], cooler['installed_stack_mm']
    if cooler['revision'] != 'PD20-Cooler-A1' or cooler['product'] != 'PD20':
        raise ValueError('Unexpected PD20 cooler contract revision or product')
    if cooler['scope']['board_b20'] != BOARD_SPECS[2][2]:
        raise ValueError('PD20 cooler contract no longer names the current B20')
    seat = cooler['installation_assumptions']['support_seat_height']
    if (seat != leg['seat_height_mm'] or cooler['installation_assumptions']['component_face'] != 'DOWN'
            or cooler['installation_assumptions']['rear_face'] != 'UP'):
        raise ValueError('PD20 installed support seat or face orientation changed; review the display transform')
    if abs(pcb['thickness'] - b20['declaredThickness']) > 1e-9:
        raise ValueError('PD20 cooler PCB thickness differs from the B20 source thickness')
    rear = -pcb['thickness']
    stop = mount['custom_stop']
    contact = rear - stop['height']
    plate_low = contact - plate['thickness']
    washer_low = plate_low - mount['washer_thickness']
    head_low = washer_low - mount['screw_head_height']
    if num(contact) != stack['native_plate_contact_face_z']:
        raise ValueError('PD20 contract plate contact face disagrees with the stop height')
    if not (stop['height'] + stop['height_tolerance'] <= pad['installed_gap_max']
            and stop['height'] - stop['height_tolerance'] >= plate['minimum_measured_unpadded_conductor_clearance']):
        raise ValueError('PD20 stop height is inconsistent with the contract gap window and clearance')
    native = {'pad': [contact, rear], 'stop': [contact, rear], 'plate': [plate_low, contact], 'washer': [washer_low, plate_low],
              'screw_head': [head_low, washer_low], 'screw_shaft': [washer_low, washer_low + mount['screw_length']], 'leg': [0, seat]}
    native = {key: [num(a), num(b)] for key, (a, b) in native.items()}
    expected = {'stop_and_pad_gap': native['pad'], 'plate': native['plate'], 'washer': native['washer'],
                'screw_head': native['screw_head'], 'screw_shaft': native['screw_shaft']}
    for key, value in expected.items():
        if installed_range(value, seat) != [num(v) for v in stack[key]]:
            raise ValueError(f'Derived installed PD20 {key} range disagrees with the cooler contract')
    if installed_range([0, rear], seat) != [stack['b20_front'], stack['b20_rear']]:
        raise ValueError('B20 installed faces disagree with the PD20 cooler contract')
    vertices, triangles = read_binary_stl(plate_bytes)
    width, height = plate['bounds'][2] - plate['bounds'][0], plate['bounds'][3] - plate['bounds'][1]
    cad_bounds = points_bounds(vertices)
    if max(abs(a - b) for a, b in zip(cad_bounds, [0, 0, 0, width, height, plate['thickness']])) > 1e-4:
        raise ValueError(f'PD20 plate STL bounds {cad_bounds} differ from the contract plate profile')
    translation = [num(plate['bounds'][0]), num(-plate['bounds'][3]), num(plate_low)]
    return {
        'product': 'PD20', 'revision': cooler['revision'], 'contract': PD20_COOLER, 'contractSha256': sha256(ROOT / PD20_COOLER),
        'status': 'Nominal simplified mechanical accessories; not electrical components, fit, insulation or thermal proof.',
        'installed': {'description': 'Rx(180 deg) about X, then +Z seat height; B20 component face down, rear plate up.',
                      'rotationXDegrees': 180, 'translationZ': seat, 'boardBFront': stack['b20_front'],
                      'boardBRear': stack['b20_rear'], 'inputSubstrate': stack['board_p_substrate']},
        'nativeZ': native,
        'plate': {'path': PD20_PLATE_STL, 'sha256': sha256(ROOT / PD20_PLATE_STL), 'material': plate['material'],
                  'electricalState': plate['electrical_state'], 'finish': plate['finish'], 'thickness': plate['thickness'],
                  'profileBounds': plate['bounds'], 'cadBounds': [num(v) for v in cad_bounds],
                  'cadFrame': f"Xcad=X-{fmt(plate['bounds'][0])}, Ycad={fmt(plate['bounds'][3])}-Y; +Z face z=3 contacts the PCB-facing pads and stops",
                  'nativeTranslation': translation, 'contactFaceZ': num(contact), 'mesh': packed_mesh(vertices, triangles)},
        'pads': [{'id': p['id'], 'device': p['device'].split()[0], 'net': p['net'], 'center': p['center'], 'size': pad['cut_size'],
                  'shownThickness': num(stop['height']), 'freeThickness': pad['nominal_thickness']} for p in pad['patches']],
        'padProduct': f"{pad['manufacturer']} {pad['product']}",
        'padNote': f"Shown at the {stop['height']:.2f} mm corner stop gap; {fmt(pad['nominal_thickness'])} mm free thickness. Compression is not simulated.",
        'noPadDevices': {'U2': pad['no_patch']['U2']},
        'mounts': [{'ref': m['ref'], 'x': m['xy'][0], 'y': m['xy'][1], 'role': m['role']} for m in cooler['mounts']],
        'hardware': {
            'screw': {'part': mount['screw'].split(' (')[0], 'headDiameter': mount['screw_head_diameter'], 'headHeight': mount['screw_head_height'],
                      'shankDiameter': pcb['hole_diameter'], 'length': mount['screw_length']},
            'washer': {'part': mount['washer'], 'od': mount['washer_od'], 'bore': mount['washer_id'], 'thickness': mount['washer_thickness']},
            'stop': {'part': stop['part'], 'od': stop['od'], 'bore': stop['bore'], 'height': stop['height'], 'material': stop['material']},
        },
        'legs': {'source': PD20_SUPPORT_SPEC, 'sha256': sha256(ROOT / PD20_SUPPORT_SPEC), 'boreDepth': leg['screw_bore']['total_blind_depth_mm'], 'name': leg['name'], 'seatHeight': leg['seat_height_mm'],
                 'base': [leg['base']['width_mm'], leg['base']['depth_mm'], leg['base']['thickness_mm']],
                 'baseCornerRadius': leg['base']['corner_radius_mm'], 'poleDiameter': leg['pole']['diameter_mm'],
                 'positions': [{'ref': m['ref'], 'x': m['xy'][0], 'y': m['xy'][1]} for m in sorted(cooler['mounts'], key=lambda m: m['ref'])]},
        'limits': ['Accessory geometry is nominal and simplified from the PD20 cooler contract; it is not a fit, insulation, retention or thermal proof.',
                   'Thermal pads are drawn at the corner stop gap; the calculated interior gap and PCB bow are not simulated.',
                   'The corner supports are the PD20 printed support (7.0 mm blind M3 bore) at B20 H4-H7; print, grip and fit are unmeasured.'],
    }


def extract():
    inputs = {}
    def read_input(relative):
        path = ROOT / relative
        inputs[relative] = sha256(path)
        return path

    for relative in ('project/pd-preview/extract.py', 'project/pd-preview/kicad_pcb.py'):
        read_input(relative)
    inventory = json.loads(read_input(INVENTORY).read_text(encoding='utf-8'))
    identities = {(p['board'], p['refdes']): line for line in inventory['lines'] for p in line['placements']}
    contract = json.loads(read_input(CONTRACT).read_text(encoding='utf-8'))['pd_stack']
    if (contract['point_transform'] != 'P(x,y) -> B(y-0.5,x+12)' or
        contract['nominal_board_p_top_z_mm'] != 11.1 or contract['cad_rotation_axis'] != [1, -1, 0] or
        contract['cad_rotation_deg'] != 180):
        raise ValueError('The adopted stack transform changed; review the viewer transform')
    receipts = {key: json.loads(read_input(path).read_text(encoding='utf-8')) for key, path in RECEIPTS.items()}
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
                    text = source.read_text(encoding='utf-8')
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
    accessories = {'pd15': cooler_accessories(read_input, boards[0]), 'pd20': pd20_cooler_accessories(read_input, boards[2])}
    shared = {'project/pd-preview/extract.py', 'project/pd-preview/kicad_pcb.py', INVENTORY, CONTRACT}
    for variant in VARIANTS:
        # The footer size is read from this board's own outline bounds; it must be a non-input board of the pair.
        main = [b for b in boards if b['id'] == variant['conversionBoardId']]
        if variant['conversionBoardId'] not in variant['boardIds'] or len(main) != 1 or any(main[0]['transform']['translation']) or main[0]['transform']['rotationDegrees']:
            raise ValueError(f"Variant {variant['id']} conversion board is not its untransformed main board")
    variant_inputs = {}
    for variant in VARIANTS:
        paths = set(shared)
        for board in boards:
            if board['id'] in variant['boardIds']:
                paths.update({board['path'], board['nativeReceipt']})
                paths.update(models[m['key']]['path'] for f in board['footprints'] for m in f['models'])
        if variant['id'] == 'pd15':
            paths.update({COOLER, LEG_SPEC, PLATE_STL})
        elif variant['id'] == 'pd20':
            paths.update({PD20_COOLER, PD20_SUPPORT_SPEC, PD20_PLATE_STL})
        variant_inputs[variant['id']] = sorted(paths)
    if set().union(*map(set, variant_inputs.values())) != set(inputs):
        raise ValueError('Per-variant input lists do not cover exactly the extracted inputs')
    return {'schemaVersion': 1, 'units': 'mm', 'coordinates': 'KiCad XY: +Y down; WRL/native XYZ: +Y up',
            'inputs': dict(sorted(inputs.items())), 'variantInputs': variant_inputs, 'variants': VARIANTS, 'boards': boards,
            'models': dict(sorted(models.items())), 'accessories': accessories,
            'limits': ['Browser assembly review of current design sources; not received hardware or manufacturing output.',
                       'Component CAD remains illustrative. Wiring and the source/cable are not included; Board P stack spacers and screws are not shown.',
                       'Nominal 11.1 mm front-plane spacing does not establish physical fit, clearance or electrical qualification.']}


def serialized(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Compare generated data without writing')
    args = parser.parse_args()
    text = serialized(extract())
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding='utf-8') != text:
            raise SystemExit('PD preview data drift: run python3 project/pd-preview/extract.py')
        print('PD preview extraction is current.')
    else:
        OUTPUT.write_text(text, encoding='utf-8')
        print(f'Wrote {OUTPUT.relative_to(ROOT)} ({len(text.encode()):,} bytes).')


if __name__ == '__main__':
    main()
