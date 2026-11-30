#!/usr/bin/env python3
"""PD20 mount envelope and rear height record (stdlib only; nominal arithmetic on retained records).

    python3 scripts/pcb/pd20-mount/mount_envelope.py           # write boards/board-b20-draft/mount-envelope.json
    python3 scripts/pcb/pd20-mount/mount_envelope.py --check   # recompute and compare with the committed record

It answers three mounting questions for PD20 = Board P r3 + B20, for any enclosure:

- the plan envelope with each corner-support variant, and whether anything stands beyond the USB-C receptacle opening;
- an envelope bound that the flush-base support must keep (112 x 97 mm);
- the stated maximum height on B20's rear face, bare and with the optional cooling plate.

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
    plate = [float(v) for v in cooler['plate']['bounds']]
    opening_x, opening_y, p_span_y = receptacle_opening_x(b20, board_p)
    require(opening_x < outline[0], 'Receptacle opening is not outside the B20 USB edge')

    variants = [variant('centred (3dp-files/pd20-corner-support)', holes, base, [0, 0], outline, plate, opening_x),
                variant('flush base (3dp-files/pd20-corner-support-flush)', holes, base, flush['base_offset_mm'], outline,
                        plate, opening_x)]
    require(variants[1]['bases_within_outline'], 'Flush bases leave the board outline')
    require(variants[1]['receptacle_is_outermost_on_usb_edge'], 'Flush mount: something stands beyond the receptacle')
    require(variants[1]['within_envelope_bound'], 'Flush mount exceeds the envelope bound')

    # Rear face, above the B20 rear surface.
    tail_max = fact(data['terminal_facts'], 'fact-c8465-lead-length-max')
    header_text = fact(data['header_facts'], 'fact-c2832269-dimensions')
    header_tail = re.search(r'(\d+(?:\.\d+)?) mm tail', header_text)
    require(header_tail, 'J5 tail length not found in fact-c2832269-dimensions')
    tail_tol = 0.2
    stack, mount, plate_c = cooler['installed_stack_mm'], cooler['mount'], cooler['plate']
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
