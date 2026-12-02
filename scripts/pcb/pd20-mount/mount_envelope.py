#!/usr/bin/env python3
"""PD20 mount envelope and rear height record (stdlib only; nominal arithmetic on retained records).

    python3 scripts/pcb/pd20-mount/mount_envelope.py           # write boards/board-b20-draft/mount-envelope.json
    python3 scripts/pcb/pd20-mount/mount_envelope.py --check   # recompute and compare with the committed record

It answers three mounting questions for PD20 = Board P r3 + B20, for any enclosure:

- the plan envelope with each corner-support variant, and whether anything stands beyond the USB-C receptacle opening;
- an envelope bound that the flush-base support must keep (112 x 97 mm);
- the stated maximum height on B20's rear face, bare and with the optional cooling plate;
- the stack of the case-coupled cooling mode and the rule that sets the screw-down standoff length.

Every input is an existing record and is hash-listed in the output, so a change to any of them shows as drift. Nothing
here reads a PCB, runs KiCad or CAD, or measures a part. Component heights under the support bases are not checked.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'boards/board-b20-draft/mount-envelope.json'
INPUTS = {
    'b20': 'boards/board-b20-draft/mechanical.json',
    'board_p': 'boards/board-p/mechanical.json',
    'cooler': 'boards/board-b20-draft/cooling/mechanical.json',
    'support_centred': '3dp-files/pd20-corner-support/spec.json',
    'support_flush': '3dp-files/pd20-corner-support-flush/spec.json',
    'standoff': '3dp-files/pd20-standoff-screw-down/spec.json',
    'floor_fixing': '3dp-files/pd20-case-floor-fixing/spec.json',
    'terminal_facts': '.claude/skills/component-kangnex-wj500v-5-08-2p-c8465/facts.json',
    'header_facts': '.claude/skills/component-xfcn-board-headers/facts.json',
}
# Upper bound the flush-base mount must keep, with the receptacle. It is a product limit recorded here so that a later
# outline or support change cannot grow the mounted footprint unnoticed. Origin: OSC Hole Field requirement P3 as
# corrected on 2026-11-30 (pd20-requirements-run2.json in that project); it is not an OSC-only dimension.
ENVELOPE_BOUND_MM = (112.0, 97.0)
# Stated maximum above B20's rear surface. It covers the optional cooling-plate stack with its recorded tolerances.
REAR_STATED_MAX_MM = 6.6
REAR_MAX_ROUNDING_MM = 0.1
# Case-coupled cooling mode (plate toward the enclosure wall, a pad between them). ASSUMED working figures until a pad
# part and an enclosure are chosen by the host: free thickness and compression of the plate-to-enclosure pad.
CASE_PAD_FREE_THICKNESS_MM = 4.0
CASE_PAD_COMPRESSION = 0.20
# Case-coupled acceptance of the inner pad gap (OSC Hole Field decision DS-253, 2026-11-30). The floor applies to the
# case-coupled mode only; the standalone window stays the cooler contract's. Basis: window minimum 1.12 mm, plus the
# 0.042 mm gap reduction calculated for the two-strip case pad at twice the typical modulus, plus 0.008 mm ASSUMED rounding.
CASE_COUPLED_GAP_FLOOR_MM = 1.17
CASE_COUPLED_KIT_STOP_MM = 1.17


class EnvelopeError(Exception):
    pass


def require(ok, message):
    if not ok:
        raise EnvelopeError(message)


def r3(value):
    return round(value + 0.0, 3)


def load(root=ROOT):
    return {key: json.loads((root / path).read_text()) for key, path in INPUTS.items()}


def fact(doc, fact_id):
    found = [f for f in doc['facts'] if f['fact_id'] == fact_id]
    require(len(found) == 1, f'{fact_id}: expected exactly one fact')
    return found[0]['value']


def receptacle_opening_x(b20, board_p):
    """B20 x of the receptacle opening: Board P's opening edge through the recorded mating transform."""
    transform = b20['pd_stack']['point_transform']
    match = re.fullmatch(r'P\(x,y\) -> B\(y([+-]\d+(?:\.\d+)?),x([+-]\d+(?:\.\d+)?)\)', transform)
    require(match, f'Unexpected mating transform {transform!r}')
    require(board_p['usb']['opening_edge'] == 'y=0', 'Board P receptacle no longer opens at its y = 0 edge')
    require(board_p['outline']['min'] == [0, 0], 'Board P outline origin moved')
    dx, dy = float(match.group(1)), float(match.group(2))
    centre_y = board_p['usb']['center'][0] + dy
    span_y = [board_p['outline']['min'][0] + dy, board_p['outline']['max'][0] + dy]
    return 0.0 + dx, centre_y, span_y


def base_rect(hole, spec_base, offset, outline):
    """Base rectangle in B20 coordinates. A flush base is offset toward the board interior on both axes."""
    x, y = hole
    cx = (outline[0] + outline[2]) / 2
    cy = (outline[1] + outline[3]) / 2
    ox = offset[0] if x < cx else -offset[0]
    oy = offset[1] if y < cy else -offset[1]
    w, d = spec_base['width_mm'], spec_base['depth_mm']
    return [r3(x + ox - w / 2), r3(y + oy - d / 2), r3(x + ox + w / 2), r3(y + oy + d / 2)]


def union(rects):
    return [min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects), max(r[3] for r in rects)]


def size(rect):
    return [r3(rect[2] - rect[0]), r3(rect[3] - rect[1])]


def variant(name, holes, spec_base, offset, outline, plate, opening_x):
    """spec_base gives the footprint of the support on the mounting side: a base, or a bare column as a square box."""
    bases = {ref: base_rect(pt, spec_base, offset, outline) for ref, pt in sorted(holes.items())}
    solid = union([outline, plate] + list(bases.values()))          # everything except the receptacle
    whole = [min(solid[0], opening_x)] + solid[1:]
    margin = r3(solid[0] - opening_x)                                # > 0: the opening is the outermost point
    fits = all(s <= b + 1e-9 for s, b in zip(size(whole), ENVELOPE_BOUND_MM))
    return {
        'support': name,
        'base_rectangles_b20_mm': bases,
        'bases_within_outline': all(outline[0] <= b[0] and outline[1] <= b[1] and b[2] <= outline[2] and b[3] <= outline[3]
                                    for b in bases.values()),
        'envelope_without_receptacle_b20_mm': [r3(v) for v in solid],
        'envelope_with_receptacle_b20_mm': [r3(v) for v in whole],
        'envelope_size_mm': size(whole),
        'receptacle_beyond_everything_else_mm': margin,
        'receptacle_is_outermost_on_usb_edge': margin > 0,
        'within_envelope_bound': fits,
        'margin_to_envelope_bound_mm': [r3(b - s) for s, b in zip(size(whole), ENVELOPE_BOUND_MM)],
    }


def compute(data):
    b20, board_p, cooler = data['b20'], data['board_p'], data['cooler']
    centred, flush = data['support_centred'], data['support_flush']
    outline = [float(v) for v in b20['outline_bounds_mm']]
    holes = b20['corner_supports']['placements']
    edge = b20['corner_supports']['edge_offset_mm']
    thickness = b20['thickness_mm']
    require(size(outline) == [float(v) for v in b20['size_mm']], 'B20 size and outline bounds disagree')
    for ref, (x, y) in holes.items():
        require(min(x - outline[0], outline[2] - x) == edge and min(y - outline[1], outline[3] - y) == edge,
                f'{ref} is not {edge} mm from its two edges')
    require(flush['pole_axis_to_flush_edge_mm'] == edge, 'Flush support edge distance differs from the corner holes')
    require(flush['derived_from']['spec'] == INPUTS['support_centred'], 'Flush support derives from another spec')
    base = centred['base']
    require(flush['base_offset_mm'] == [base['width_mm'] / 2 - edge, base['depth_mm'] / 2 - edge],
            'Flush offset does not put the base edge on the board edge')
    seat = centred['seat_height_mm']
    standoff = data['standoff']
    require(standoff['derived_from']['spec'] == INPUTS['support_centred'], 'Standoff derives from another spec')
    pole = centred['pole']['diameter_mm']
    require(standoff['host_end']['seat_diameter_mm'] == pole and pole / 2 < edge, 'Standoff column would cross the board edge')
    column = {'width_mm': pole, 'depth_mm': pole}
    plate = [float(v) for v in cooler['plate']['bounds']]
    opening_x, opening_y, p_span_y = receptacle_opening_x(b20, board_p)
    require(opening_x < outline[0], 'Receptacle opening is not outside the B20 USB edge')

    variants = [variant('centred (3dp-files/pd20-corner-support)', holes, base, [0, 0], outline, plate, opening_x),
                variant('flush base (3dp-files/pd20-corner-support-flush)', holes, base, flush['base_offset_mm'], outline,
                        plate, opening_x),
                variant('screw-down standoff (3dp-files/pd20-standoff-screw-down)', holes, column, [0, 0], outline,
                        plate, opening_x)]
    require(variants[1]['bases_within_outline'], 'Flush bases leave the board outline')
    require(variants[1]['receptacle_is_outermost_on_usb_edge'], 'Flush mount: something stands beyond the receptacle')
    require(variants[1]['within_envelope_bound'], 'Flush mount exceeds the envelope bound')
    require(variants[2]['bases_within_outline'] and variants[2]['receptacle_is_outermost_on_usb_edge']
            and variants[2]['within_envelope_bound'], 'Screw-down mount leaves the outline, the receptacle rule or the bound')

    # Rear face, above the B20 rear surface.
    tail_max = fact(data['terminal_facts'], 'fact-c8465-lead-length-max')
    header_text = fact(data['header_facts'], 'fact-c2832269-dimensions')
    header_tail = re.search(r'(\d+(?:\.\d+)?) mm tail', header_text)
    require(header_tail, 'J5 tail length not found in fact-c2832269-dimensions')
    tail_tol = 0.2
    stack, mount, plate_c = cooler['installed_stack_mm'], cooler['mount'], cooler['plate']
    pad_c = cooler['pad']
    rear = stack['b20_rear']
    require(stack['b20_front'] == seat and r3(rear - seat) == thickness, 'Cooler stack and support seat disagree')
    head_nominal = r3(stack['screw_head'][1] - rear)
    plate_top = r3(stack['plate'][1] - rear)
    with_tolerances = r3(mount['custom_stop']['height'] + mount['custom_stop']['height_tolerance']
                         + plate_c['thickness'] + plate_c['thickness_tolerance']
                         + mount['washer_thickness'] + mount['washer_thickness_tolerance'] + mount['screw_head_height'])
    require(with_tolerances <= REAR_STATED_MAX_MM, 'Cooler stack exceeds the stated rear maximum')
    require(REAR_STATED_MAX_MM - with_tolerances < REAR_MAX_ROUNDING_MM, 'Stated rear maximum is no longer the rounded stack')
    bare_terminal = r3(tail_max - thickness)
    require(bare_terminal < REAR_STATED_MAX_MM, 'Terminal tails exceed the stated rear maximum')

    body = fact(data['terminal_facts'], 'fact-c8465-dimensions')
    terminal_max = r3(body['body_height'] + body['body_tolerance'])

    # Case-coupled mode: host board, standoff, B20, stop gap, plate, pad, enclosure wall.
    head_stack = r3(mount['washer_thickness'] + mount['screw_head_height'])
    air = plate_c['minimum_measured_unpadded_conductor_clearance']
    pad_compressed = r3(CASE_PAD_FREE_THICKNESS_MM * (1 - CASE_PAD_COMPRESSION))
    pad_compressed_min = r3(head_stack + air)
    require(pad_compressed >= pad_compressed_min, 'Assumed case pad is thinner than the corner screw heads plus clearance')
    fixed = r3(thickness + mount['custom_stop']['height'] + plate_c['thickness'] + pad_compressed)
    length = standoff['length']
    web = length['minimum_solid_web_mm']
    standoff_min = r3(centred['screw_bore']['total_blind_depth_mm'] + standoff['host_end']['blind_bore_depth_mm'] + web)
    require(length['reference_length_mm'] >= standoff_min, 'Reference standoff is shorter than its two bores and web')
    # Case-floor fixing: the screw comes from the enclosure floor through spacer, plate, stop and B20 into a cap.
    floor = data['floor_fixing']
    spacer = floor['floor_spacer']
    require(spacer['height_mm'] == pad_compressed, 'Floor spacer height differs from the compressed working pad')
    require(spacer['bore_diameter_mm'] == plate_c['mount_hole_diameter'] and spacer['outer_diameter_mm'] == mount['washer_od'],
            'Floor spacer no longer matches the plate hole or washer seat')
    cap = floor['retaining_cap']
    require(cap['length_mm'] <= terminal_max, 'Retaining cap is taller than the tallest component-face item on record')
    floor_fixed = r3(spacer['height_mm'] + plate_c['thickness'] + mount['custom_stop']['height'] + thickness)
    insertion = [mount['support']['minimum_engagement'],
                 r3(centred['screw_bore']['total_blind_depth_mm'] - mount['support']['bore_depth_tolerance'] - mount['support']['minimum_tip_margin'])]
    wall_gap = r3(plate[0] - opening_x)
    floor_block = {
        'state': 'OPTION, NOT RUN. Added parts in 3dp-files/pd20-case-floor-fixing; nothing is printed, fitted or measured.',
        'use': 'PD20 fixed to the enclosure floor at H4-H7; no host board carries it. The enclosure and the floor spacer set '
               'the pad compression and the position of the USB opening.',
        'floor_spacer_height_mm': spacer['height_mm'],
        'floor_spacer_height_basis': 'equals the compressed working pad; a different pad needs a different spacer',
        'stack_above_floor_inner_face_mm': {'floor_spacer_and_pad': spacer['height_mm'], 'plate': plate_c['thickness'],
                                            'stop_and_inner_pad_gap_nominal': mount['custom_stop']['height'], 'b20': thickness,
                                            'b20_component_face': floor_fixed, 'retaining_cap_top': r3(floor_fixed + cap['length_mm']),
                                            'tallest_component_face_item_on_record': r3(floor_fixed + terminal_max)},
        'screw_length_rule': f'Length under head = floor thickness + insulating flange under the head + {floor_fixed} + insertion',
        'screw_insertion_range_mm': insertion,
        'corner_head_stack_between_plate_and_floor_mm': 0.0,
        'retaining_cap_load': cap['load'],
        'floating_requirements': floor['floating_requirements'],
        'plate_edge_to_wall_at_usb_opening_mm': wall_gap,
        'plate_edge_to_wall_margin_mm': r3(wall_gap - air),
        'plate_edge_note': 'A wall whose inner face is at the receptacle opening is this far from the plate edge (nominal). '
                           'The margin over the cooler clearance criterion is the second figure.',
        'host_decisions': ['floor thickness, hole diameter and counterbore', 'insulating screw or shoulder bushing', 'spacer material',
                           'USB opening', 'whether the enclosure is grounded'],
        'hosts': {'zudo-osc-hole-field': 'Uses this option by owner decision DS-251 of that project. The screw-down standoff host value stays unset.'},
    }
    hosts = {}
    for host, entry in sorted(length['host_values'].items()):
        value = entry['length_mm']
        require(value is None or value >= max(standoff_min, terminal_max), f'{host}: standoff length {value} mm is too short')
        hosts[host] = {'length_mm': value, 'state': entry['state'] if value is None else 'SET in the standoff spec'}
    case_coupled = {
        'state': 'OPTION, NOT RUN. The plate-to-enclosure thermal path, the pad, its compression and the enclosure are '
                 'unqualified and no part is chosen.',
        'orientation': 'Cooling plate toward the enclosure wall, a pad between them; B20 component face and Board P r3 '
                       'toward the host board; four screw-down standoffs at H4-H7 between B20 and the host board.',
        'case_pad_assumed': {
            'requirement': 'Electrically insulating, compressible thermal pad between the plate and the enclosure wall',
            'free_thickness_mm': CASE_PAD_FREE_THICKNESS_MM, 'compression': CASE_PAD_COMPRESSION,
            'compressed_thickness_mm': pad_compressed,
            'basis': 'ASSUMED. About 20 % compression is the owner figure; the thickness is the smallest 0.5 mm step whose '
                     'compressed height clears the corner screw heads. No pad part is selected.',
        },
        'corner_screw_heads_above_plate_outer_face_mm': head_stack,
        'compressed_pad_minimum_mm': pad_compressed_min,
        'working_pad_clears_corner_screw_heads': {
            'state': 'WORKING FIGURE (kept 2026-11-30): 4.0 mm free, 3.2 mm compressed. ASSUMED until a pad part is chosen.',
            'compressed_thickness_mm': pad_compressed, 'required_minimum_mm': pad_compressed_min,
            'margin_mm': r3(pad_compressed - pad_compressed_min), 'holds': pad_compressed >= pad_compressed_min,
            'consequence': 'No relief pockets in the enclosure wall are assumed.',
        },
        'compressed_pad_minimum_basis': f'washer and head {head_stack} mm plus the cooler contract clearance {air} mm, so that '
                                        'the heads, which touch the plate, do not reach a flat enclosure wall. A thinner pad '
                                        'needs relief pockets in the wall or insulated heads.',
        'stack_from_host_mounting_face_mm': {
            'standoff': 'L',
            'b20': thickness, 'stop_and_inner_pad_gap_nominal': mount['custom_stop']['height'],
            'plate': plate_c['thickness'], 'case_pad_compressed_assumed': pad_compressed,
            'fixed_part_total': fixed,
        },
        'standoff_length_rule': f'L = D - {fixed}, with D the distance from the host mounting face to the enclosure inner '
                                'face. Nominal 1.20 mm stop; a thinner selected stop shortens the fixed part by the difference.',
        'standoff_minimum_length_mm': {'two_bores_and_web': standoff_min,
                                       'tallest_component_face_item_on_record': terminal_max,
                                       'note': 'Host parts facing B20, Board P r3 tails and wiring add to the second figure.'},
        'standoff_reference_length_mm': length['reference_length_mm'],
        'host_values': hosts,
        'recess_below_plate_outer_face_mm': {
            'j6_j7_tails_minimum': r3(plate_top - bare_terminal),
            'j5_tails_nominal': r3(plate_top - (float(header_tail.group(1)) - thickness)),
            'not_on_record': ['J10 / J11 tails', 'H1-H3 Board P screw heads', 'U2 thermal-hole solder'],
            'note': 'These stand in the plate\'s through reliefs. A pad laid over a relief can reach them.',
        },
        'gap_witness_holes_covered': sorted(w['id'] for w in plate_c['gap_witness_holes']),
        'inner_gap_acceptance': {
            'state': 'WORKING RULE (OSC Hole Field decision DS-253, 2026-11-30). Set from a calculated tolerance sweep, not a '
                     'yield forecast; no gap has been measured.',
            'applies_to': 'Case-coupled mode only. Standalone PD20 keeps the cooler contract window '
                          f"{pad_c['installed_gap_min']} to {pad_c['installed_gap_max']} mm unchanged.",
            'measured_gap_floor_mm': CASE_COUPLED_GAP_FLOOR_MM, 'measured_gap_maximum_mm': pad_c['installed_gap_max'],
            'measurement': 'Both W1 and W3, plate downward, before the case pad is fitted.',
            'basis': f"{pad_c['installed_gap_min']} mm window minimum + 0.042 mm calculated reduction at twice the typical "
                     'pad modulus (case-pad-strips-load-case.json) + 0.008 mm ASSUMED rounding.',
            'kit_stop_set_mm': sorted(set(mount['custom_stop']['selectable_heights']) | {CASE_COUPLED_KIT_STOP_MM}),
            'kit_part': f'One added {CASE_COUPLED_KIT_STOP_MM} mm matched stop set for the case-coupled kit '
                        '(manufacturing/pd20-case-coupled/kit/). The cooler contract stop set is not changed.',
            'failure_path': ['Reseat once and measure again.', 'Retry the stops of the kit set and measure again.',
                             'If either gap still fails, the board stays a standalone PD20.'],
            'not_allowed': 'No shimming, bending or re-flattening of the board or the plate.',
            'if_the_osc_prototype_unit_fails': 'Back to the design authority. Stated fallback: 10 to 15 % case-pad '
                                               'compression and a recomputed floor.',
        },
        'fixing_options': {
            'host_board_standoff': 'Screw-down standoff between B20 and a host board (3dp-files/pd20-standoff-screw-down). Kept for hosts '
                                   'that carry PD20 on a board. The stack and length rule above describe it.',
            'case_floor': floor_block,
        },
    }
    return {
        'schema_version': 1,
        'product': 'PD20 (Board P r3 + B20)',
        'status': 'NOMINAL RECORD. Arithmetic on retained contracts, specs and drawing facts. Nothing is printed, '
                  'fitted or measured; physical fit and retention are NOT RUN.',
        'frame': 'B20 PCB front view, mm: x 0..110 left to right, y -10..85 top to bottom. The USB edge is x = 0.',
        'board_outline_b20_mm': outline,
        'receptacle': {
            'opening_x_b20_mm': opening_x, 'centre_y_b20_mm': r3(opening_y), 'board_p_span_y_b20_mm': [r3(v) for v in p_span_y],
            'basis': "Board P r3's y = 0 edge through the mating transform " + b20['pd_stack']['point_transform'],
            'limit': 'The opening is taken at Board P\'s edge. Whether the receptacle shell stands beyond that edge is not '
                     'in boards/board-p/mechanical.json, so the true margin may be larger; it is unmeasured.',
        },
        'plan_envelope': {
            'envelope_bound_mm': list(ENVELOPE_BOUND_MM),
            'envelope_bound_basis': 'Upper bound for the flush-base mount including the receptacle. A product limit; the '
                                    'standalone board does not have to shrink to it and the centred mount is not held to it.',
            'cooling_plate_bounds_b20_mm': plate,
            'cooling_plate_note': 'Optional part; it lies inside the outline, so it changes no envelope figure.',
            'variants': variants,
        },
        'front_side_heights_below_component_face_mm': {
            'support_seat': seat,
            'support_base_top': r3(seat - base['thickness_mm']),
            'terminal_drawing_maximum': terminal_max,
            'clearance_terminal_to_mounting_surface': r3(seat - terminal_max),
            'clearance_terminal_to_support_base_top': r3(seat - base['thickness_mm'] - terminal_max),
            'board_p_substrate': [r3(seat - v) for v in reversed(stack['board_p_substrate'])],
            'note': 'A flush base lies under the board. No per-part height table exists for the parts under each base; the '
                    'tallest B20 part on record is the C8465 terminal, which is not under a base at its current position.',
        },
        'rear_face_heights_above_rear_surface_mm': {
            'stated_maximum': REAR_STATED_MAX_MM,
            'stated_maximum_above_support_adhesive_face': r3(rear + REAR_STATED_MAX_MM),
            'stated_maximum_scope': 'Holds for the bare board and for the optional PD20-Cooler-A1 stack. A build without the '
                                    'plate must use support screws whose heads stay under it.',
            'bare_board': {
                'j6_j7_tails_nominal': r3(tail_max - tail_tol - thickness),
                'j6_j7_tails_maximum': bare_terminal,
                'j6_j7_basis': f'C8465 drawing tail maximum {tail_max} mm below the seating plane, nominal {thickness} mm board',
                'j5_tails_nominal': r3(float(header_tail.group(1)) - thickness),
                'not_on_record': ['J10 / J11 tail length', 'support screw head for a build without the plate',
                                  'solder fillet heights'],
            },
            'with_optional_cooling_plate': {
                'state': cooler['status'],
                'plate_top_nominal': plate_top,
                'screw_head_top_nominal': head_nominal,
                'screw_head_top_with_recorded_tolerances': with_tolerances,
                'where': 'Screw heads at H4-H7 only; the plate covers the board inside ' + json.dumps(plate),
                'tolerance_note': 'Stop, plate and washer tolerances from the cooler contract; the ISO 7380-1 head height '
                                  'has no retained source or tolerance.',
            },
        },
        'case_coupled_mode': case_coupled,
        'not_changed': 'No PCB, schematic, BOM, cooler contract or existing printed part is changed by this record.',
        'inputs_sha256': {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in INPUTS.values()},
    }


def render(record):
    return json.dumps(record, indent=2, ensure_ascii=False) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args(argv)
    try:
        text = render(compute(load()))
    except EnvelopeError as error:
        print(f'FAIL: {error}')
        return 1
    if args.check:
        if not OUT.is_file() or OUT.read_text() != text:
            print(f'FAIL: {OUT.relative_to(ROOT)} is stale; re-run without --check and review the change')
            return 1
        print('PASS: PD20 mount envelope record is current (nominal arithmetic; not a fit or CAD check)')
        return 0
    OUT.write_text(text)
    print(text, end='')
    return 0


if __name__ == '__main__':
    sys.exit(main())
