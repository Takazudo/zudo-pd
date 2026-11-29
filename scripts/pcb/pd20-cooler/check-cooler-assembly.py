#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["cadquery==2.6.1"]
# ///
"""PD20-only complete-assembly screen of PD20-Cooler-A1 on native B20 + Board P r3 solids.

Reuses the unmodified native STEP helpers of scripts/pcb/export-assembly-preview.py and the
B20 driver scripts/pcb/board-b20/assembly-preview.py (thickness-from-stackup native_parts),
then adds the PD20 plate, pads, PEEK stops, washers, M3 screws and the four printed corner
supports in the native B20 frame (front z=0, rear z=-1.6, X=Xpcb, Y=-Ypcb; Board P r3 at
+11.1 mm on the front side). Every cooler solid is screened against every fitted B20 and
Board P r3 component and both substrates; supports against both boards; leaded tails and
leadless thermal-hole solder envelopes against the plate; Board P stack screw heads against
the cooler; tool access to every corner screw. Only documented intentional contacts are
excepted. The complete STEP is a local-only, ignored derivative.

Before any CAD work the checker validates its inputs and fails closed:
- the native receipt must be a PASS for exactly this B20 + Board P r3 pair (hashes, exporter);
- the contract must be the PD20 contract and its mechanical bounds must be self-consistent
  (gap window, stop height, pad thickness, screw insertion inside the support bore, seats).
--self-test runs those validators on deliberately wrong inputs (PD15 receipt, stale hash,
wrong exporter, invalid stop/screw/pad bounds, a patch moved into a relief) and fails unless
every case is rejected.

Nominal CAD screening only: physical fit, real tails/fillets, hardware tolerance, pad
compression, insulation and retention remain unmeasured.
"""
import argparse
import copy
import itertools
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/schgen'))
from sexp import atom, find_all, load  # noqa: E402

CONTRACT_PATH = ROOT / 'boards/board-b20-draft/cooling/mechanical.json'
B20_CONTRACT_PATH = ROOT / 'boards/board-b20-draft/mechanical.json'
SUPPORT_SPEC = ROOT / '3dp-files/pd20-corner-support/spec.json'
PD15_LEG_SPEC = ROOT / '3dp-files/adhesive-leg/spec.json'
EXPORTER = ROOT / 'scripts/pcb/export-assembly-preview.py'
B20_DRIVER = ROOT / 'scripts/pcb/board-b20/assembly-preview.py'
B20_PCB = ROOT / 'boards/board-b20-draft/board-b20-draft.kicad_pcb'
P_PCB = ROOT / 'boards/board-p/board-p.kicad_pcb'
TOUCH_MM3 = .005
LEADED = ('J5', 'J6', 'J7', 'J10', 'J11')
# Project assumptions without a supplier envelope.
EXISTING_HEAD = {'diameter_mm': 6.0, 'height_mm': 3.0}
P_SPACER_DIAMETER_MM = 6.0
FILLET_ALLOWANCE_MM = .5
THROUGH_TAIL_DEPTH_MM = 12.0
THERMAL_HOLE_SOLDER_BUMP_MM = .25
DRIVER_DIAMETER_MM = 6.0
DRIVER_LENGTH_MM = 30.0


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Rejected(ValueError):
    pass


def require(ok, text):
    if not ok:
        raise Rejected(text)


def validate_receipt(receipt, hashes, exporter_sha):
    require(receipt.get('status') == 'PASS', 'Native assembly receipt is not a PASS')
    require(receipt.get('board_b') == 'board-b20-draft' and receipt.get('board_p') == 'board-p',
            f"Receipt is for {receipt.get('board_b')} + {receipt.get('board_p')}, not the PD20 pair")
    require(receipt.get('pcb_sha256') == hashes, 'Receipt PCB hashes are stale for the current B20 + Board P r3 bytes')
    require(receipt.get('generator_sha256') == exporter_sha, 'Receipt was produced by a different exporter')


def validate_mechanics(contract, b20_contract, support_spec):
    """Fail closed on a self-inconsistent PD20 cooler contract (cheap; no CAD)."""
    require(contract.get('product') == 'PD20' and contract.get('revision') == 'PD20-Cooler-A1', 'Not the PD20 cooler contract')
    pcb, pad, mount, plate = contract['pcb'], contract['pad'], contract['mount'], contract['plate']
    stop, sup = mount['custom_stop'], mount['support']
    require(sorted(contract['copper_keepout']['layers']) == ['B.Cu', 'F.Cu', 'In1.Cu', 'In2.Cu'], 'Exclusion must cover all four copper layers')
    require({m['ref'] for m in contract['mounts']} == {'H4', 'H5', 'H6', 'H7'}, 'Unreviewed mount set')
    for m in contract['mounts']:
        require(tuple(b20_contract['corner_supports']['placements'][m['ref']]) == tuple(m['xy']), f"{m['ref']} differs from the B20 support datum")
    require(pad['incoming_local_thickness_min'] > pad['installed_gap_max'], 'Pad cannot fill the maximum installed gap')
    require(pad['installed_gap_min'] < pad['installed_gap_max'], 'Invalid installed gap window')
    heights = stop['selectable_heights']
    require(stop['height'] in heights, 'Nominal stop is not one of the selectable heights')
    require(plate['minimum_measured_unpadded_conductor_clearance'] <= min(heights) - stop['height_tolerance'] - stop['creep_allowance'],
            'Stop height leaves less than the minimum unpadded rear clearance')
    require(max(heights) + stop['height_tolerance'] <= pad['installed_gap_max'], 'Stop height exceeds the gap window')
    require(stop['bore'] > pcb['hole_diameter'] and stop['od'] <= pcb['keepout_diameter'], 'Stop bore/OD invalid')
    require(plate['mount_hole_diameter'] > pcb['hole_diameter'], 'Plate hole does not pass the M3 screw')
    require(mount['washer_od'] > plate['mount_hole_diameter'] + 2 * plate['maximum_assembly_registration_radial'], 'Washer does not seat around the plate hole')
    stack = pcb['thickness'] + stop['height'] + plate['thickness'] + mount['washer_thickness']
    insertion = mount['screw_length'] - stack
    tip_floor = sup['blind_bore_depth'] - insertion
    require(abs(insertion - sup['nominal_insertion']) < 1e-6 and abs(tip_floor - sup['nominal_tip_to_floor']) < 1e-6,
            'Contract screw insertion/tip values disagree with the stack')
    bore_spec = support_spec['screw_bore']
    depth, depth_tol = bore_spec['total_blind_depth_mm'], bore_spec.get('depth_tolerance_mm', sup['bore_depth_tolerance'])
    # Bottoming: longest screw, thinnest stack (thinnest selectable stop, creep), shallowest printed bore of the actual support.
    stack_min = (pcb['thickness'] * .9 + min(heights) - stop['height_tolerance'] - stop['creep_allowance']
                 + plate['thickness'] - plate['thickness_tolerance'] + mount['washer_thickness'] - mount['washer_thickness_tolerance'])
    worst_tip = depth - depth_tol - (mount['screw_length'] + mount['screw_length_tolerance'] - stack_min)
    require(worst_tip >= sup['minimum_tip_margin'], f"Screw can bottom in the support bore (worst tip margin {worst_tip:.3f} mm < {sup['minimum_tip_margin']} mm)")
    # Engagement: shortest screw, thickest stack (thickest selectable stop).
    stack_max = (pcb['thickness'] * 1.1 + max(heights) + stop['height_tolerance'] + plate['thickness'] + plate['thickness_tolerance']
                 + mount['washer_thickness'] + mount['washer_thickness_tolerance'])
    worst_engagement = mount['screw_length'] - mount['screw_length_tolerance'] - stack_max
    require(worst_engagement >= sup['minimum_engagement'], f"Thread engagement {worst_engagement:.3f} mm below {sup['minimum_engagement']} mm")
    require(depth == sup['blind_bore_depth'] and depth_tol == sup['bore_depth_tolerance'], 'Support spec bore differs from the cooler contract')
    require(support_spec.get('product') == 'PD20' and sha(SUPPORT_SPEC) == sup['source']['spec_sha256'], 'Support spec is not the contract-bound PD20 corner support')
    st = contract['installed_stack_mm']
    require(abs(st['plate'][0] - st['b20_rear'] - stop['height']) < 1e-6 and abs(st['plate'][1] - st['plate'][0] - plate['thickness']) < 1e-6,
            'Installed stack heights disagree with stop/plate thickness')
    return {'stack_mm': round(stack, 4), 'nominal_insertion_mm': round(insertion, 4), 'nominal_tip_to_floor_mm': round(tip_floor, 4),
            'worst_case_tip_margin_mm': round(worst_tip, 4), 'worst_case_engagement_mm': round(worst_engagement, 4),
            'basis': 'tip: L+0.29, thinnest selectable stop -tol -creep, PCB -10 %, plate/washer -tol, bore depth -0.2; '
                     'engagement: L-0.29, thickest selectable stop +tol, PCB +10 %, plate/washer +tol'}


def validate_patches(contract):
    """Patches must lie inside the plate profile (2D, Shapely-free bounding test against reliefs and outline)."""
    x0, y0, x1, y1 = contract['plate']['bounds']
    w, h = contract['pad']['cut_size']
    for patch in contract['pad']['patches']:
        cx, cy = patch['center']
        px0, py0, px1, py1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
        require(x0 <= px0 and px1 <= x1 and y0 <= py0 and py1 <= y1, f"{patch['id']} outside the plate outline")
        for r in contract['plate']['through_reliefs']:
            if r['kind'] == 'roundrect':
                rx0, ry0, rx1, ry1 = r['bounds']
                hit = px0 < rx1 and px1 > rx0 and py0 < ry1 and py1 > ry0
            else:
                (rcx, rcy), rr = r['center'], r['radius']
                hit = math.hypot(max(px0 - rcx, 0, rcx - px1), max(py0 - rcy, 0, rcy - py1)) < rr
            require(not hit, f"{patch['id']} overlaps relief {r['id']}")


def self_test(contract, b20_contract, receipt, hashes, exporter_sha, support):
    """Each mutation must be rejected by its intended guard: the rejection text must contain the expected reason."""
    cases = []

    def case(name, expected, fn):
        try:
            fn()
            cases.append({'case': name, 'expected_reason': expected, 'rejected': False, 'reason_matches': False})
        except Rejected as error:
            cases.append({'case': name, 'expected_reason': expected, 'rejected': True, 'reason': str(error),
                          'reason_matches': expected in str(error)})

    pd15_path = ROOT / 'boards/board-b/assembly-preview-p15-a1/verification.json'
    pd15 = json.loads(pd15_path.read_text()) if pd15_path.is_file() else {**receipt, 'board_b': 'board-b', 'board_p': 'board-p15'}
    case('wrong-product receipt (PD15 Board B + P15)', 'not the PD20 pair', lambda: validate_receipt(pd15, hashes, exporter_sha))
    stale = copy.deepcopy(receipt)
    stale['pcb_sha256'] = {**hashes, 'board-b20-draft': contract['provenance']['baseline_b20_sha256']}
    case('stale receipt (pre-cooler B20 hash)', 'hashes are stale', lambda: validate_receipt(stale, hashes, exporter_sha))
    case('receipt from a different exporter', 'different exporter', lambda: validate_receipt(receipt, hashes, '0' * 64))

    def mutated(path, value, consistent_screw=False):
        bad = copy.deepcopy(contract)
        node = bad
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
        if consistent_screw:
            m, p_, sup = bad['mount'], bad['pcb'], bad['mount']['support']
            stack = p_['thickness'] + m['custom_stop']['height'] + bad['plate']['thickness'] + m['washer_thickness']
            sup['nominal_insertion'] = m['screw_length'] - stack
            sup['nominal_tip_to_floor'] = sup['blind_bore_depth'] - sup['nominal_insertion']
        return bad
    for name, path, value, expected, consistent in [
            ('stop below unpadded clearance', ('mount', 'custom_stop', 'selectable_heights'), [0.6, 1.2], 'minimum unpadded rear clearance', False),
            ('stop above gap window', ('mount', 'custom_stop', 'selectable_heights'), [1.2, 1.30], 'exceeds the gap window', False),
            ('screw bottoms in support bore', ('mount', 'screw_length'), 12, 'can bottom in the support bore', True),
            ('screw too short for thread engagement', ('mount', 'screw_length'), 8, 'Thread engagement', True),
            ('pad thinner than the gap window', ('pad', 'incoming_local_thickness_min'), 1.2, 'cannot fill the maximum installed gap', False),
            ('plate hole does not pass M3', ('plate', 'mount_hole_diameter'), 2.9, 'does not pass the M3 screw', False),
            ('exclusion omits In2.Cu', ('copper_keepout', 'layers'), ['F.Cu', 'In1.Cu', 'B.Cu'], 'all four copper layers', False)]:
        bad = mutated(path, value, consistent)
        case(f'invalid mechanics: {name}', expected, lambda bad=bad: validate_mechanics(bad, b20_contract, support))
    moved = copy.deepcopy(contract)
    moved['pad']['patches'][0]['center'] = [37.2, 24.0]
    case('patch moved over the J5/H3 relief', 'overlaps relief', lambda: validate_patches(moved))
    wrong = copy.deepcopy(contract)
    wrong['product'] = 'PD15'
    case('PD15-labelled contract', 'Not the PD20 cooler contract', lambda: validate_mechanics(wrong, b20_contract, support))
    pd15_leg = json.loads(PD15_LEG_SPEC.read_text())
    case('PD15 adhesive leg (4.5 mm bore) as the corner support', 'can bottom in the support bore',
         lambda: validate_mechanics(contract, b20_contract, pd15_leg))
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt', type=Path, default=ROOT / 'boards/board-b20-draft/assembly-preview/verification.json')
    parser.add_argument('--plate-step', type=Path, default=ROOT / 'manufacturing/pd20-cooler/cad/PD20-plate-A1.step')
    parser.add_argument('--kicad-cli', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--step-output', type=Path, required=True, help='Local-only ignored complete assembly STEP')
    parser.add_argument('--self-test-only', action='store_true', help='run only the input validators and their negative controls')
    args = parser.parse_args()
    for name in ('receipt', 'plate_step', 'output', 'step_output'):
        setattr(args, name, getattr(args, name).resolve())
    contract = json.loads(CONTRACT_PATH.read_text())
    b20_contract = json.loads(B20_CONTRACT_PATH.read_text())
    receipt = json.loads(args.receipt.read_text())
    hashes = {'board-b20-draft': sha(B20_PCB), 'board-p': sha(P_PCB)}
    exporter_sha = sha(EXPORTER)
    support = json.loads(SUPPORT_SPEC.read_text())
    controls = self_test(contract, b20_contract, receipt, hashes, exporter_sha, support)
    base = {'schema_version': 1, 'revision': contract['revision'], 'product': contract['product'], 'pcb_sha256': hashes,
            'contract_sha256': sha(CONTRACT_PATH), 'checker_sha256': sha(Path(__file__)), 'negative_controls': controls}
    try:
        validate_receipt(receipt, hashes, exporter_sha)
        mechanics = validate_mechanics(contract, b20_contract, support)
        validate_patches(contract)
    except Rejected as error:
        report = {**base, 'status': 'FAIL', 'input_rejected': str(error)}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps({'status': 'FAIL', 'input_rejected': str(error)}))
        raise SystemExit(1)
    controls_ok = all(c['rejected'] and c['reason_matches'] for c in controls)
    if args.self_test_only:
        report = {**base, 'status': 'PASS' if controls_ok else 'FAIL', 'mechanics': mechanics, 'scope': 'input validators only'}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps({'status': report['status'], 'controls': [(c['case'], c['rejected']) for c in controls]}, indent=2))
        raise SystemExit(0 if controls_ok else 1)

    import cadquery as cq
    spec = importlib.util.spec_from_file_location('b20_assembly_preview', B20_DRIVER)
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    ap = driver.ap

    def bounds(shape):
        b = shape.BoundingBox()
        return [b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax]

    def near(a, b, margin=0.0):
        return all(a[k] < b[k + 3] + margin and a[k + 3] > b[k] - margin for k in range(3))

    def ring(outer, inner, z0, z1, x, y):
        work = cq.Workplane('XY').circle(outer / 2)
        if inner:
            work = work.circle(inner / 2)
        return work.extrude(z1 - z0).translate((x, -y, z0)).val()

    def screen(left, right, allowed=()):
        lb = {k: bounds(v) for k, v in left.items()}
        rb = {k: bounds(v) for k, v in right.items()}
        contacts, failures, checked = [], [], 0
        pairs = (itertools.combinations(left.items(), 2) if left is right
                 else ((a_, b_) for a_ in left.items() for b_ in right.items()))
        for (a, sa), (b, sb) in pairs:
            if True:
                if a == b or not near(lb[a], rb[b]):
                    continue
                checked += 1
                volume = sa.intersect(sb).Volume()
                if volume <= TOUCH_MM3:
                    continue
                row = {'a': a, 'b': b, 'intersection_mm3': round(volume, 4)}
                if any((a.endswith(x) and b.endswith(y)) or (a.endswith(y) and b.endswith(x)) for x, y in allowed):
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
                if not near(sb, tb[target], 6.0):
                    continue
                d = shape.distance(tshape)
                if best is None or d < best[0]:
                    best = (d, name, target)
        return None if best is None else {'distance_mm': round(best[0], 4), 'item': best[1], 'target': best[2]}

    legs_spec = support
    profile = json.loads((ROOT / support['screw_bore']['aperture_reference']).read_text())['selected_profile']['centered_vertices_xy_mm']
    bore_depth = support['screw_bore']['total_blind_depth_mm']
    b_tree, p_tree = load(B20_PCB), load(P_PCB)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pd20-cooler-assembly-', dir=args.output.parent) as temporary:
        scratch = Path(temporary)
        (scratch / 'b').mkdir()
        (scratch / 'p').mkdir()
        b_core, b_parts, _, _ = driver.native_parts(b_tree, B20_PCB.parent, scratch / 'b', args.kicad_cli)
        p_core, p_parts, _, _ = driver.native_parts(p_tree, P_PCB.parent, scratch / 'p', args.kicad_cli)
    p_core = ap.place_board_p(p_core, b20_contract)
    p_parts = {ref: ap.place_board_p(part, b20_contract) for ref, part in p_parts.items()}
    for ref, part in b_parts.items():
        native = receipt['native_step_datums']['board-b20-draft']['component_bounds_mm'][ref]
        require(max(abs(a - b) for a, b in zip(bounds(part), native)) <= .012, f'B20 {ref} differs from the native receipt bounds')

    pad, mount, plate_c = contract['pad'], contract['mount'], contract['plate']
    stop = mount['custom_stop']
    front, rear = 0.0, -contract['pcb']['thickness']
    contact = rear - stop['height']
    plate_outer = contact - plate_c['thickness']
    washer_outer = plate_outer - mount['washer_thickness']
    head_outer = washer_outer - mount['screw_head_height']
    x0, _, _, y1 = plate_c['bounds']
    plate = cq.importers.importStep(str(args.plate_step)).val().translate((x0, -y1, plate_outer))
    cooler = {'plate': plate}
    w, h = pad['cut_size']
    for patch in pad['patches']:
        x, y = patch['center']
        cooler['pad/' + patch['id']] = cq.Workplane('XY').box(w, h, stop['height']).translate((x, -y, rear - stop['height'] / 2)).val()
    for m in contract['mounts']:
        ref, (x, y) = m['ref'], m['xy']
        cooler[f'{ref}/stop'] = ring(stop['od'], stop['bore'], contact, rear, x, y)
        cooler[f'{ref}/washer'] = ring(mount['washer_od'], mount['washer_id'], washer_outer, plate_outer, x, y)
        cooler[f'{ref}/screw_head'] = ring(mount['screw_head_diameter'], 0, head_outer, washer_outer, x, y)
        cooler[f'{ref}/screw_shank'] = ring(contract['pcb']['hole_diameter'], 0, washer_outer, washer_outer + mount['screw_length'], x, y)
    seat = legs_spec['seat_height_mm']
    base_s, pole = legs_spec['base'], legs_spec['pole']
    legs, floors = {}, {}
    for m in contract['mounts']:
        ref, (x, y) = m['ref'], m['xy']
        bore = cq.Workplane('XY').polyline(profile).close().extrude(bore_depth).translate((x, -y, front)).val()
        legs[f'support/{ref}/pole'] = ring(pole['diameter_mm'], 0, front, seat - base_s['thickness_mm'], x, y).cut(bore)
        floors[f'support/{ref}/below_bore_floor'] = ring(pole['diameter_mm'], 0, front + bore_depth, seat, x, y)
        legs[f'support/{ref}/base'] = (cq.Workplane('XY').rect(base_s['width_mm'], base_s['depth_mm']).extrude(base_s['thickness_mm'])
                                       .edges('|Z').fillet(base_s['corner_radius_mm']).translate((x, -y, seat - base_s['thickness_mm'])).val())
    board = {'b20/substrate': b_core, **{'b20/' + k: v for k, v in b_parts.items()},
             'board-p/substrate': p_core, **{'board-p/' + k: v for k, v in p_parts.items()}}
    # Intentional contacts: the thread-forming M3 shank fills the zero-clearance Ø3.0 PCB hole and the support bore.
    shank_allowed = [('/screw_shank', 'b20/substrate'), ('/screw_shank', '/pole')]
    cooler_vs_board = screen(cooler, board, shank_allowed)
    cooler_internal = screen(cooler, cooler)
    cooler_vs_supports = screen(cooler, legs, shank_allowed)
    # The shank may cut the aperture walls (thread forming) only above the modelled bore floor.
    shank_vs_floor = screen({k: v for k, v in cooler.items() if k.endswith('/screw_shank')}, floors)
    supports_vs_board = screen(legs, board)
    mount_rows = []
    for m in contract['mounts']:
        ref, (x, y) = m['ref'], m['xy']
        driver_col = {f'{ref}/driver': ring(DRIVER_DIAMETER_MM, 0, head_outer - DRIVER_LENGTH_MM, head_outer, x, y)}
        hits = screen(driver_col, {**board, **legs, **{k: v for k, v in cooler.items() if not k.startswith(ref + '/')}})
        rear_env = {f'{ref}/rear_stop_envelope': ring(contract['pcb']['rear_stop_envelope_diameter'], 0, contact, rear, x, y)}
        rear_hits = screen(rear_env, {k: v for k, v in board.items() if k != 'b20/substrate'})
        mount_rows.append({'reference': ref, 'center_mm': [x, y],
                           'driver_column': {'diameter_mm': DRIVER_DIAMETER_MM, 'length_mm': DRIVER_LENGTH_MM, 'side': 'rear (up in service)',
                                             'obstructed_by': sorted({r['b'] for r in hits['failures']})},
                           'rear_stop_envelope': {'status': 'PASS' if not rear_hits['failures'] else 'FAIL', **rear_hits},
                           'support_pole_nearest_component': minimum_distance({f'support/{ref}/pole': legs[f'support/{ref}/pole']},
                                                                              {k: v for k, v in board.items() if k not in ('b20/substrate', 'board-p/substrate')})})
    # Rear tails: leaded connectors extruded far beyond the rear; leadless thermal holes get a solder-bump envelope.
    leaded, bumps = {}, {}
    for fp in find_all(b_tree, 'footprint'):
        props = {atom(n[1]): atom(n[2]) for n in find_all(fp, 'property')}
        ref = props['Reference']
        at = [float(atom(v)) for v in find_all(fp, 'at')[0][1:]]
        theta = math.radians(at[2] if len(at) > 2 else 0)
        for p in find_all(fp, 'pad'):
            if atom(p[2]) != 'thru_hole':
                continue
            pa = [float(atom(v)) for v in find_all(p, 'at')[0][1:3]]
            size = [float(atom(v)) for v in find_all(p, 'size')[0][1:3]]
            px = at[0] + pa[0] * math.cos(theta) + pa[1] * math.sin(theta)
            py = at[1] - pa[0] * math.sin(theta) + pa[1] * math.cos(theta)
            name = f"{ref}.{atom(p[1])}@{px:.2f},{py:.2f}"
            if ref in LEADED:
                leaded['tail/' + name] = ring(2 * (max(size) / 2 + FILLET_ALLOWANCE_MM), 0, rear - THROUGH_TAIL_DEPTH_MM, rear, px, py)
            else:
                bumps['bump/' + name] = ring(max(size), 0, rear - THERMAL_HOLE_SOLDER_BUMP_MM, rear, px, py)
    plate_only = {'plate': cooler['plate']}
    tail_screen = screen(leaded, plate_only)
    bump_screen = screen(bumps, plate_only)
    patch_cover = {f"pad/{p['id']}": cooler['pad/' + p['id']] for p in pad['patches']}
    bumps_outside_patches = {k: v for k, v in bumps.items() if not any(near(bounds(v), bounds(s)) for s in patch_cover.values())}
    bump_clear = minimum_distance(bumps_outside_patches, plate_only) if bumps_outside_patches else None
    heads = {}
    for hole in b20_contract['pd_stack']['mounting_holes']:
        x, y = hole['center_mm']
        heads[f"existing/{hole['ref']}/rear_head"] = ring(EXISTING_HEAD['diameter_mm'], 0, rear - EXISTING_HEAD['height_mm'], rear, x, y)
        heads[f"existing/{hole['ref']}/p_spacer"] = ring(P_SPACER_DIAMETER_MM, 0, 0, 11.1, x, y)
    head_screen = screen(heads, {**cooler, **legs})
    tail_distance = minimum_distance(leaded, plate_only)
    head_distance = minimum_distance({k: v for k, v in heads.items() if k.endswith('rear_head')}, plate_only)
    # Nominal CAD sits at the nominal stop; a thinner selected stop, stop tolerance/creep and plate flatness can bring
    # the plate closer, so nominal clearances must exceed the measured criterion by those allowances.
    allowance = ((stop['height'] - min(stop['selectable_heights'])) + stop['height_tolerance'] + stop['creep_allowance']
                 + contract['compression_model']['plate_flatness_allowance_mm'])
    min_gap = plate_c['minimum_measured_unpadded_conductor_clearance'] + allowance
    failures = (cooler_vs_board['failures'] + cooler_internal['failures'] + cooler_vs_supports['failures'] + shank_vs_floor['failures'] + supports_vs_board['failures']
                + tail_screen['failures'] + bump_screen['failures'] + head_screen['failures']
                + [f for r in mount_rows for f in r['rear_stop_envelope']['failures']]
                + [{'driver_obstructed': r['reference'], 'by': r['driver_column']['obstructed_by']} for r in mount_rows if r['driver_column']['obstructed_by']])
    checks = {'no_unintended_intersections': not failures,
              'leaded_tails_clear_plate_by_minimum': tail_distance is None or tail_distance['distance_mm'] >= min_gap,
              'thermal_hole_bumps_outside_patches_clear_by_minimum': bump_clear is None or bump_clear['distance_mm'] >= min_gap,
              'existing_heads_clear_plate_by_minimum': head_distance is None or head_distance['distance_mm'] >= min_gap,
              'negative_controls_all_rejected': controls_ok}
    status = 'PASS' if all(checks.values()) else 'FAIL'
    assembly = cq.Assembly(name='pd20_cooler_a1_installed_review')
    for name, shape in {**board, **cooler, **legs}.items():
        assembly.add(shape, name=name.replace('/', '__'))
    args.step_output.parent.mkdir(parents=True, exist_ok=True)
    assembly.export(str(args.step_output))
    ap.clean_step(args.step_output)
    report = {
        **base, 'status': status, 'checks': checks, 'mechanics': mechanics,
        'plate_step_sha256': sha(args.plate_step), 'support_spec_sha256': sha(SUPPORT_SPEC), 'b20_contract_sha256': sha(B20_CONTRACT_PATH),
        'native_receipt': str(args.receipt.relative_to(ROOT)) if args.receipt.is_relative_to(ROOT) else str(args.receipt),
        'native_receipt_sha256': sha(args.receipt), 'exporter_sha256': exporter_sha, 'b20_driver_sha256': sha(B20_DRIVER),
        'native_frame': 'B20 front z=0, rear z=-1.6, X=Xpcb, Y=-Ypcb; Board P r3 placed by the reviewed face-to-face transform at +11.1 mm',
        'stack_z_mm': {'front': front, 'rear': rear, 'contact': round(contact, 4), 'plate_outer': round(plate_outer, 4),
                       'washer_outer': round(washer_outer, 4), 'head_outer': round(head_outer, 4)},
        'fitted_components': {'board-b20-draft': len(b_parts), 'board-p': len(p_parts)},
        'cooler_solids': sorted(cooler), 'supports': sorted(legs),
        'cooler_vs_assembly': cooler_vs_board, 'cooler_internal': cooler_internal, 'cooler_vs_supports': cooler_vs_supports,
        'supports_vs_boards': supports_vs_board, 'shank_vs_support_bore_floor': shank_vs_floor, 'mounts': mount_rows,
        'support': {'spec': str(SUPPORT_SPEC.relative_to(ROOT)), 'spec_sha256': sha(SUPPORT_SPEC), 'bore_depth_mm': bore_depth,
                    'aperture_vertices': len(profile), 'nominal_shank_tip_to_bore_floor_mm': round(bore_depth - (washer_outer + mount['screw_length'] - front), 4)},
        'rear_tails': {'scope': f'Every leaded B20 PTH pad (J5/J6/J7/J10/J11), radius + {FILLET_ALLOWANCE_MM} mm fillet allowance, '
                                f'extruded {THROUGH_TAIL_DEPTH_MM} mm beyond the rear', 'pads_checked': len(leaded), **tail_screen,
                       'nearest_to_plate': tail_distance},
        'thermal_hole_solder': {'scope': f'Every leadless B20 PTH (U1-U3 thermal holes): pad-diameter column {THERMAL_HOLE_SOLDER_BUMP_MM} mm '
                                         'proud of the rear (PROJECT assumption; via fill/tent is a fabrication-review item)',
                                'holes_checked': len(bumps), **bump_screen, 'outside_patches_nearest_to_plate': bump_clear},
        'existing_hardware': {'assumption': f'Ø{EXISTING_HEAD["diameter_mm"]} x {EXISTING_HEAD["height_mm"]} mm rear screw heads and Ø{P_SPACER_DIAMETER_MM} mm '
                                            'Board P r3 spacer columns at H1-H3; actual hardware unselected', **head_screen,
                              'nearest_head_to_plate': head_distance},
        'local_only_step': {'path': str(args.step_output.relative_to(ROOT)) if args.step_output.is_relative_to(ROOT) else str(args.step_output),
                            'sha256': sha(args.step_output), 'bytes': args.step_output.stat().st_size,
                            'storage': 'ignored local-only derivative; never commit or upload'},
        'clearance_requirement': {'measured_criterion_mm': plate_c['minimum_measured_unpadded_conductor_clearance'],
                                  'allowance_thinnest_stop_tolerance_creep_plate_flatness_mm': round(allowance, 4),
                                  'required_nominal_cad_clearance_mm': round(min_gap, 4)},
        'failures': failures,
        'limits': ['Nominal CAD solids; threads, fillets, edge breaks, real tails/solder, hardware tolerance and board bow are not modelled.',
                   'Pads are rigid blocks at the corner stop height; interior compression is the separate calculated sensitivity.',
                   'Existing screw/spacer, driver and solder-bump envelopes are project assumptions, not supplier dimensions.',
                   'No electrical, insulation, thermal or retention qualification is implied.'],
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': status, 'checks': checks, 'failures': len(failures), 'output': str(args.output)}, indent=2))
    raise SystemExit(0 if status == 'PASS' else 1)


if __name__ == '__main__':
    main()
