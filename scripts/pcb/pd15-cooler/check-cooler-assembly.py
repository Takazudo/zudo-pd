#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["cadquery==2.6.1"]
# ///
"""PD15-only complete-assembly screen of the A1 cooler on native Board B + P15 solids.

Reuses the unmodified scripts/pcb/export-assembly-preview.py native STEP import
(that file is hash-bound by the B20 receipt and must not change) and adds the A1
plate, pads, PEEK screws, washers, stops, nuts and the 18 mm legs in the native
Board B frame (front z=0, rear z=-1.6, X=Xpcb, Y=-Ypcb). Every cooler solid is
screened against every fitted B/P15 component and both substrates; both faces of
each fastener, maximum tail/solder envelopes, existing H1-H7 hardware envelopes,
legs and driver access are reported. Only documented intentional contacts are
excepted. The complete STEP is a local-only, ignored derivative.

Nominal CAD screening only: physical fit, real tails/fillets, hardware tolerances,
pad compression, insulation and retention remain unmeasured.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import tempfile

import cadquery as cq

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/schgen'))
from sexp import atom, find_all, load  # noqa: E402

CONTRACT_PATH = ROOT / 'boards/board-b/cooling/mechanical.json'
LEG_SPEC = ROOT / '3dp-files/adhesive-leg/spec.json'
EXPORTER = ROOT / 'scripts/pcb/export-assembly-preview.py'
TOUCH_MM3 = .005
# Project assumptions for existing hardware without a supplier envelope (design review section 4).
EXISTING_HEAD = {'diameter_mm': 6.0, 'height_mm': 3.0}
P15_SPACER_DIAMETER_MM = 6.0
FILLET_ALLOWANCE_MM = .5
THROUGH_TAIL_DEPTH_MM = 12.0
DRIVER_DIAMETER_MM = 4.0
DRIVER_LENGTH_MM = 30.0


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_exporter():
    spec = importlib.util.spec_from_file_location('export_assembly_preview', EXPORTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def bounds(shape):
    b = shape.BoundingBox()
    return [b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax]


def bbox_near(a, b, margin=0.0):
    return all(a[k] < b[k + 3] + margin and a[k + 3] > b[k] - margin for k in range(3))


def ring(outer, inner, z0, z1, x, y):
    work = cq.Workplane('XY').circle(outer / 2)
    if inner:
        work = work.circle(inner / 2)
    return work.extrude(z1 - z0).translate((x, -y, z0)).val()


def cylinder(diameter, z0, z1, x, y):
    return ring(diameter, 0, z0, z1, x, y)


def hex_nut(across_flats, bore, z0, z1, x, y):
    corners = across_flats / math.cos(math.radians(30))
    return cq.Workplane('XY').polygon(6, corners).circle(bore / 2).extrude(z1 - z0).translate((x, -y, z0)).val()


def cooler_solids(contract, plate_step):
    mount, pad = contract['mount'], contract['pad']
    stop, washer = mount['custom_stop'], mount['front_washer']
    rear, front = -contract['pcb']['thickness'], 0.0
    gap = stop['height']  # positive stop sets the nominal 1.20 mm installed pad gap
    contact = rear - gap
    plate_top = contact - contract['plate']['thickness']
    plate = cq.importers.importStep(str(plate_step)).val().translate((contract['plate']['bounds'][0], -contract['plate']['bounds'][3], plate_top))
    solids = {'plate': plate}
    w, h = pad['cut_size']
    for patch in pad['patches']:
        x, y = patch['center']
        solids['pad/' + patch['id']] = cq.Workplane('XY').box(w, h, gap).translate((x, -y, rear - gap / 2)).val()
    nut_z0 = plate_top - mount['washer_thickness']
    for hole in contract['holes']:
        ref, (x, y) = hole['ref'], hole['xy']
        head_z0 = front + washer['thickness']
        solids[f'{ref}/front_washer'] = ring(washer['od'], washer['bore'], front, head_z0, x, y)
        solids[f'{ref}/screw_head'] = cylinder(mount['screw_head_diameter'], head_z0, head_z0 + mount['screw_head_height'], x, y)
        solids[f'{ref}/screw_shank'] = cylinder(2.0, head_z0 - mount['screw_length'], head_z0, x, y)
        solids[f'{ref}/stop_flange'] = ring(stop['flange_od'], stop['bore'], contact, rear, x, y)
        solids[f'{ref}/stop_pilot'] = ring(stop['pilot_od'], stop['bore'], rear, rear + stop['pilot_length'], x, y)
        solids[f'{ref}/rear_washer'] = ring(mount['washer_od'], mount['washer_id'], nut_z0, plate_top, x, y)
        solids[f'{ref}/nut'] = hex_nut(mount['nut_across_flats'], 2.0, nut_z0 - mount['nut_height'], nut_z0, x, y)
    return solids, {'front': front, 'rear': rear, 'contact': contact, 'plate_top': plate_top, 'nut_top': nut_z0 - mount['nut_height']}


def leg_solids(spec):
    seat = spec['seat_height_mm']
    base, pole = spec['base'], spec['pole']
    rows = {}
    for ref, (x, y) in spec['assembly']['corner_centers_pcb_mm'].items():
        rows[f'leg/{ref}/pole'] = cylinder(pole['diameter_mm'], 0, seat - base['thickness_mm'], x, y)
        rows[f'leg/{ref}/base'] = (cq.Workplane('XY').rect(base['width_mm'], base['depth_mm']).extrude(base['thickness_mm'])
                                    .edges('|Z').fillet(base['corner_radius_mm'])
                                    .translate((x, -y, seat - base['thickness_mm'])).val())
    return rows


def tht_pads(tree):
    rows = []
    for fp in find_all(tree, 'footprint'):
        ref = {atom(n[1]): atom(n[2]) for n in find_all(fp, 'property')}['Reference']
        at = [float(atom(v)) for v in find_all(fp, 'at')[0][1:]]
        theta = math.radians(at[2] if len(at) > 2 else 0)
        for pad in find_all(fp, 'pad'):
            if atom(pad[2]) != 'thru_hole':
                continue
            pa = [float(atom(v)) for v in find_all(pad, 'at')[0][1:3]]
            size = [float(atom(v)) for v in find_all(pad, 'size')[0][1:3]]
            # KiCad footprint rotation is clockwise in the +Y-down PCB view.
            x = at[0] + pa[0] * math.cos(theta) + pa[1] * math.sin(theta)
            y = at[1] - pa[0] * math.sin(theta) + pa[1] * math.cos(theta)
            rows.append({'ref': ref, 'pad': atom(pad[1]), 'center_mm': [round(x, 4), round(y, 4)], 'radius_mm': max(size) / 2})
    return rows


def screen(left, right, allowed=()):
    lb = {k: bounds(v) for k, v in left.items()}
    rb = {k: bounds(v) for k, v in right.items()}
    contacts, failures, checked = [], [], 0
    for a, sa in left.items():
        for b, sb in right.items():
            if a == b or not bbox_near(lb[a], rb[b]):
                continue
            checked += 1
            volume = sa.intersect(sb).Volume()
            if volume <= TOUCH_MM3:
                continue
            row = {'a': a, 'b': b, 'intersection_mm3': round(volume, 4)}
            if any(a.endswith(x) and b.endswith(y) or a.endswith(y) and b.endswith(x) for x, y in allowed):
                contacts.append(row)
            else:
                failures.append(row)
    return {'bbox_pairs_checked': checked, 'allowed_contacts': contacts, 'failures': failures}


def minimum_distance(items, targets):
    best = None
    tb = {k: bounds(v) for k, v in targets.items()}
    for name, shape in items.items():
        sb = bounds(shape)
        for target, tshape in targets.items():
            if not bbox_near(sb, tb[target], 6.0):
                continue
            d = shape.distance(tshape)
            if best is None or d < best[0]:
                best = (d, name, target)
    return None if best is None else {'distance_mm': round(best[0], 4), 'item': best[1], 'target': best[2]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--board-b', type=Path, default=ROOT / 'boards/board-b/board-b.kicad_pcb')
    parser.add_argument('--project-dir', type=Path, default=ROOT / 'boards/board-b')
    parser.add_argument('--receipt', type=Path, required=True, help='Native B+P15 assembly receipt (export-assembly-preview verification.json)')
    parser.add_argument('--plate-step', type=Path, default=ROOT / 'manufacturing/pd15-cooler/cad/PD15-plate-A1.step')
    parser.add_argument('--kicad-cli', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--step-output', type=Path, required=True, help='Local-only ignored complete assembly STEP')
    args = parser.parse_args()
    for name in ('board_b', 'project_dir', 'receipt', 'plate_step', 'output', 'step_output'):
        setattr(args, name, getattr(args, name).resolve())
    exporter = load_exporter()
    contract = json.loads(CONTRACT_PATH.read_text())
    legs = json.loads(LEG_SPEC.read_text())
    receipt = json.loads(args.receipt.read_text())
    b_pcb, p_pcb = args.board_b.resolve(), ROOT / 'boards/board-p15/board-p15-draft.kicad_pcb'
    hashes = {'board-b': sha(b_pcb), 'board-p15': sha(p_pcb)}
    if receipt.get('status') != 'PASS' or receipt.get('board_p') != 'board-p15' or receipt.get('pcb_sha256') != hashes:
        raise SystemExit('Native receipt is not a PASS for exactly this Board B + P15 pair')
    if receipt.get('generator_sha256') != sha(EXPORTER):
        raise SystemExit('Native receipt was produced by a different exporter')
    board_contract = json.loads((ROOT / 'boards/board-b/mechanical.json').read_text())
    b_tree, p_tree = load(b_pcb), load(p_pcb)
    with tempfile.TemporaryDirectory(prefix='pd15-cooler-assembly-', dir=args.output.parent) as temporary:
        scratch = Path(temporary)
        (scratch / 'b').mkdir()
        (scratch / 'p').mkdir()
        b_core, b_parts, _, _ = exporter.native_parts(b_tree, args.project_dir.resolve(), scratch / 'b', args.kicad_cli)
        p_core, p_parts, _, _ = exporter.native_parts(p_tree, p_pcb.parent, scratch / 'p', args.kicad_cli)
    p_core = exporter.place_board_p(p_core, board_contract)
    p_parts = {ref: exporter.place_board_p(part, board_contract) for ref, part in p_parts.items()}
    for ref, part in b_parts.items():
        native = receipt['native_step_datums']['board-b']['component_bounds_mm'][ref]
        if max(abs(a - b) for a, b in zip(bounds(part), native)) > .012:
            raise SystemExit(f'Board B {ref} differs from the native receipt bounds')
    cooler, z = cooler_solids(contract, args.plate_step)
    leg = leg_solids(legs)
    board = {'board-b/substrate': b_core, **{'board-b/' + k: v for k, v in b_parts.items()},
             'board-p15/substrate': p_core, **{'board-p15/' + k: v for k, v in p_parts.items()}}
    # Intentional contacts: pads, stops and front washers bear on the PCB/plate faces
    # (zero-volume touches); the modelled shank fills the threadless nut bore.
    allowed = [('/screw_shank', '/nut')]
    cooler_vs_board = screen(cooler, board)
    cooler_vs_cooler = screen(cooler, cooler, allowed)
    cooler_vs_legs = screen(cooler, leg)
    # Both-face envelopes and service/driver columns per mount.
    envelope = contract['pcb']['hardware_envelope_diameter']
    mount_rows = []
    for hole in contract['holes']:
        ref, (x, y) = hole['ref'], hole['xy']
        own = {k: v for k, v in cooler.items() if k.startswith(ref + '/')}
        front_env = {f'{ref}/front_envelope': cylinder(envelope, z['front'], z['front'] + .5 + contract['mount']['screw_head_height'], x, y)}
        rear_env = {f'{ref}/rear_envelope': cylinder(envelope, z['contact'], z['rear'], x, y)}
        front = screen(front_env, {**board, **leg})
        rear = screen(rear_env, {k: v for k, v in board.items() if k != 'board-b/substrate'})
        driver = {f'{ref}/driver': cylinder(DRIVER_DIAMETER_MM, z['front'] + .5 + contract['mount']['screw_head_height'],
                                            z['front'] + DRIVER_LENGTH_MM, x, y)}
        driver_hits = screen(driver, {**board, **leg})
        mount_rows.append({
            'reference': ref, 'center_mm': [x, y],
            'front_face_envelope': {'diameter_mm': envelope, 'status': 'PASS' if not front['failures'] else 'FAIL', **front,
                                    'nearest': minimum_distance(front_env, {**{k: v for k, v in board.items() if k != 'board-b/substrate'}, **leg})},
            'rear_face_envelope': {'diameter_mm': envelope, 'status': 'PASS' if not rear['failures'] else 'FAIL', **rear},
            'front_hardware_nearest': minimum_distance({k: v for k, v in own.items() if k.endswith(('front_washer', 'screw_head'))},
                                                       {**{k: v for k, v in board.items() if k != 'board-b/substrate'}, **leg}),
            'driver_column': {'diameter_mm': DRIVER_DIAMETER_MM, 'length_mm': DRIVER_LENGTH_MM,
                              'obstructed_by': sorted({row['b'] for row in driver_hits['failures']})},
        })
    # Rear conductors and existing hardware against the plate (through reliefs; any tail length).
    pads = tht_pads(b_tree)
    tails = {f"tail/{p['ref']}.{p['pad']}": cylinder(2 * (p['radius_mm'] + FILLET_ALLOWANCE_MM), z['rear'] - THROUGH_TAIL_DEPTH_MM, z['rear'],
                                                       p['center_mm'][0], p['center_mm'][1]) for p in pads}
    heads = {}
    for ref, (x, y) in [*((h['ref'], h['center_mm']) for h in board_contract['pd_stack']['mounting_holes']),
                        *board_contract['corner_supports']['placements'].items()]:
        heads[f'existing/{ref}/rear_head'] = cylinder(EXISTING_HEAD['diameter_mm'], z['rear'] - EXISTING_HEAD['height_mm'], z['rear'], x, y)
    spacers = {f'existing/{h["ref"]}/p15_spacer': cylinder(P15_SPACER_DIAMETER_MM, 0, 11.1, *h['center_mm'])
               for h in board_contract['pd_stack']['mounting_holes']}
    plate_only = {'plate': cooler['plate']}
    tail_screen = screen(tails, plate_only)
    head_screen = screen({**heads, **spacers}, {**cooler})
    terminal_tails = [p for p in pads if p['ref'] in ('J6', 'J7')]
    rear_gap = {'nominal_plate_contact_to_rear_copper_mm': round(z['rear'] - z['contact'], 3),
                'minimum_allowed_installed_gap_mm': contract['pad']['installed_gap_min'],
                'project_minimum_unpadded_clearance_mm': contract['plate']['minimum_measured_unpadded_conductor_clearance']}
    failures = (cooler_vs_board['failures'] + cooler_vs_cooler['failures'] + cooler_vs_legs['failures'] + tail_screen['failures']
                + head_screen['failures'] + [f for m in mount_rows for f in m['front_face_envelope']['failures'] + m['rear_face_envelope']['failures']])
    tail_distance = minimum_distance(tails, plate_only)
    head_distance = minimum_distance(heads, plate_only)
    h8_needs_p15_removal = any(o.startswith('board-p15/') for o in mount_rows[0]['driver_column']['obstructed_by'])
    status = 'PASS' if not failures and tail_distance['distance_mm'] >= rear_gap['project_minimum_unpadded_clearance_mm'] else 'FAIL'
    assembly = cq.Assembly(name='pd15_cooler_a1_installed_review')
    for name, shape in {**board, **cooler, **leg}.items():
        assembly.add(shape, name=name.replace('/', '__'))
    args.step_output.parent.mkdir(parents=True, exist_ok=True)
    assembly.export(str(args.step_output))
    exporter.clean_step(args.step_output)
    report = {
        'schema_version': 1, 'status': status, 'revision': contract['revision'],
        'pcb_sha256': hashes, 'contract_sha256': sha(CONTRACT_PATH), 'plate_step_sha256': sha(args.plate_step),
        'leg_spec_sha256': sha(LEG_SPEC), 'helper_sha256': sha(ROOT / 'scripts/pcb/board_b_cooler.py'), 'native_receipt': str(args.receipt.relative_to(ROOT)) if args.receipt.resolve().is_relative_to(ROOT) else str(args.receipt),
        'native_receipt_sha256': sha(args.receipt), 'exporter_sha256': sha(EXPORTER), 'checker_sha256': sha(Path(__file__)),
        'native_frame': 'Board B front z=0, rear z=-1.6, X=Xpcb, Y=-Ypcb; P15 placed by the reviewed face-to-face transform',
        'stack_z_mm': {k: round(v, 4) for k, v in z.items()},
        'fitted_components': {'board-b': len(b_parts), 'board-p15': len(p_parts)},
        'cooler_solids': sorted(cooler), 'legs': sorted(leg),
        'cooler_vs_assembly': cooler_vs_board, 'cooler_internal': cooler_vs_cooler, 'cooler_vs_legs': cooler_vs_legs,
        'mounts': mount_rows,
        'h8_service': {'driver_column_obstructed_by_p15': h8_needs_p15_removal,
                       'consequence': 'Install and retain H8 before mating P15; remove P15 before servicing H8.' if h8_needs_p15_removal else 'H8 driver column is clear of P15'},
        'rear_tail_and_solder': {'scope': f'Every Board B plated through-hole pad, radius + {FILLET_ALLOWANCE_MM} mm fillet allowance, extruded {THROUGH_TAIL_DEPTH_MM} mm beyond the rear (longer than any tail; plate reliefs are full-depth)',
                                 'pads_checked': len(tails), **tail_screen, 'nearest_to_plate': tail_distance,
                                 'j6_j7_manufacturer_maximum_tail_mm': board_contract['terminal_blocks']['maximum_tail_projection_mm'],
                                 'j6_j7_pads': len(terminal_tails)},
        'existing_hardware': {'assumption': f'Ø{EXISTING_HEAD["diameter_mm"]} × {EXISTING_HEAD["height_mm"]} mm rear screw-head envelopes at H1-H7 and Ø{P15_SPACER_DIAMETER_MM} mm P15 spacer columns at H1-H3; actual hardware unmeasured',
                              **head_screen, 'nearest_head_to_plate': head_distance},
        'unpadded_rear_clearance': rear_gap,
        'local_only_step': {'path': str(args.step_output), 'sha256': sha(args.step_output), 'bytes': args.step_output.stat().st_size,
                            'storage': 'ignored local-only derivative; never commit or upload'},
        'failures': failures,
        'limits': ['Nominal CAD solids; threads, fillets, edge breaks, real tails/solder, hardware tolerance and board bow are not modelled.',
                   'Pads are rigid 1.20 mm blocks at the nominal installed gap; compression and creep are not simulated.',
                   'Existing screw/spacer and driver envelopes are project assumptions, not supplier dimensions.',
                   'No electrical, insulation, thermal or retention qualification is implied.'],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': status, 'failures': len(failures), 'h8_driver_blocked_by_p15': h8_needs_p15_removal,
                      'nearest_tail_to_plate': tail_distance, 'output': str(args.output)}, indent=2))
    raise SystemExit(0 if status == 'PASS' else 1)


if __name__ == '__main__':
    main()
