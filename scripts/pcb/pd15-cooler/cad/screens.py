"""Geometric screens and the thermal sensitivity table for PD15-Cooler-A1.

Inputs are the contract and the parsed final PCB files. These are 2D nominal
screens of saved geometry; they do not replace native KiCad DRC, refill or
connectivity, and they do not qualify physical fit, insulation or temperature.
"""
import math

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from cooler_common import ALUMINIUM_DENSITY_G_CM3, QUAD_SEGS, normalize_net
from pcb_geometry import footprint, layer_fills, on_layer, polygons

RELIEF_CONNECTORS = ('J5', 'J6', 'J7', 'J10', 'J11')
RELIEF_MIN_CLEARANCE_MM = 2.0
EXISTING_SUPPORTS = {'H1': 'P15 support', 'H2': 'P15 support', 'H3': 'P15 support',
                     'H4': 'adhesive leg', 'H5': 'adhesive leg', 'H6': 'adhesive leg', 'H7': 'adhesive leg'}
EPS = 1e-6
# Device thermal-via arrays ring the exposed tab about 1 mm outside its pad edge.
THERMAL_VIA_REACH_MM = 1.5


def r6(v):
    return round(float(v), 6)


def pcb_net_for(board, label):
    nets = {p['net'] for p in board['pads'] if p['net']} | {z['net'] for z in board['zones'] if z['net']}
    matches = sorted(n for n in nets if normalize_net(n) == normalize_net(label))
    if len(matches) != 1:
        raise ValueError(f'Contract net {label!r} matches PCB nets {matches}')
    return matches[0]


def patch_analysis(contract, board, plate):
    expected_vias = contract.data['preserved_layout']['thermal_via_arrays']
    reg = contract.plate['maximum_assembly_registration_radial']
    b_fills = layer_fills(board, 'B.Cu')
    rows = []
    for patch in contract.pad['patches']:
        poly = contract.patch_poly(patch)
        net = pcb_net_for(board, patch['net'])
        dev = footprint(board, patch['device'])
        tab = max(dev['pads'], key=lambda p: p['geom'].area)
        if tab['net'] != net:
            raise ValueError(f"{patch['device']} tab net {tab['net']} is not {net}")
        vias = sorted((v for v in board['vias'] if v['net'] == net and tab['geom'].distance(Point(v['position'])) <= THERMAL_VIA_REACH_MM),
                      key=lambda v: v['position'])
        if len(vias) != expected_vias[patch['device']]:
            raise ValueError(f"{patch['device']}: {len(vias)} thermal vias, contract preserves {expected_vias[patch['device']]}")
        same = [g for n, g in b_fills if n == net]
        parts = [q for g in same for q in polygons(g)]
        connected = [q for q in parts if any(q.intersects(v['geom']) for v in vias)]
        connected_geom = unary_union(connected).intersection(poly) if connected else poly.difference(poly)
        islands = unary_union([q for q in parts if q not in connected]).intersection(poly) if len(parts) > len(connected) else None
        unrelated, unrelated_geoms = [], []
        for n, g in b_fills:
            if n != net:
                a = g.intersection(poly).area
                if a > EPS:
                    unrelated.append({'kind': 'B.Cu fill', 'net': n, 'area_mm2': r6(a)})
                    unrelated_geoms.append(g.intersection(poly))
        for t in board['tracks']:
            if t['layer'] == 'B.Cu' and t['geom'].intersects(poly) and t['net'] != net:
                unrelated.append({'kind': 'B.Cu track', 'net': t['net'], 'start': list(t['start']), 'end': list(t['end']),
                                  'area_mm2': r6(t['geom'].intersection(poly).area)})
                unrelated_geoms.append(t['geom'].intersection(poly))
        for v in board['vias']:
            if v['geom'].intersects(poly) and v['net'] != net:
                unrelated.append({'kind': 'via', 'net': v['net'], 'position': [r6(c) for c in v['position']],
                                  'diameter_mm': v['size'], 'area_mm2': r6(v['geom'].intersection(poly).area)})
                unrelated_geoms.append(v['geom'])
        for p in board['pads']:
            if on_layer(p['layers'], 'B.Cu') and p['geom'].intersects(poly) and p['net'] != net and p['type'] != 'np_thru_hole':
                unrelated.append({'kind': f"{p['type']} pad", 'net': p['net'], 'pad': f"{p['ref']}.{p['number']}",
                                  'area_mm2': r6(p['geom'].intersection(poly).area)})
                unrelated_geoms.append(p['geom'])
        same_net_tracks = sum(1 for t in board['tracks'] if t['layer'] == 'B.Cu' and t['net'] == net and t['geom'].intersects(poly))
        ink = []
        for t in board['texts']:
            if t['layer'] == 'B.SilkS' and t['geom'].intersects(poly):
                ink.append({'text': t['text'], 'approximate_area_mm2': r6(t['geom'].intersection(poly).area)})
        art = unary_union([Polygon(g['points'])
                           for g in board['graphics'] if g['layer'] == 'B.SilkS' and g['kind'] == 'gr_poly' and len(g['points']) >= 4])
        art_area = art.intersection(poly).area if not art.is_empty else 0.0
        coverage = min(poly.exterior.distance(Point(v['position'])) - v['size'] / 2 for v in vias)
        recorded = patch.get('connected_rear_fill_in_patch_mm2')
        rows.append({
            'patch': patch['id'], 'device': patch['device'], 'contract_net': patch['net'], 'pcb_net': net,
            'center_mm': patch['center'], 'bounds_mm': [r6(c) for c in poly.bounds],
            'thermal_vias': len(vias),
            'connected_rear_fill_in_patch_mm2': r6(connected_geom.area),
            'contract_recorded_connected_rear_fill_mm2': recorded,
            'delta_vs_contract_mm2': r6(connected_geom.area - recorded) if recorded is not None else None,
            'unconnected_same_net_fill_in_patch_mm2': r6(islands.area) if islands is not None else 0.0,
            'same_net_rear_tracks_under_patch': same_net_tracks,
            'unrelated_conductors_under_patch': unrelated,
            'rear_silkscreen_text_under_patch': ink,
            'rear_artwork_polygon_area_under_patch_mm2': r6(art_area),
            'rear_ink_note': 'B.SilkS ink (artwork polygons and approximate text extents) lies between copper and pad; its thickness is part of the measured gap.',
            'outside_plate_mm2': r6(poly.difference(plate).area),
            'nominal_plate_edge_or_witness_land_mm': r6(poly.distance(plate.boundary)),
            'thermal_via_annulus_coverage_nominal_mm': r6(coverage),
            'thermal_via_annulus_coverage_after_registration_mm': r6(coverage - reg),
            '_geom': {'patch': poly, 'connected': connected_geom, 'vias': vias, 'unrelated': unrelated_geoms,
                      'artwork': art.intersection(poly) if not art.is_empty else art},
        })
    return rows


def geometric_screen(contract, board, p15, plate, cad_check):
    failures = []

    def require(ok, text):
        if not ok:
            failures.append(text)

    holes = []
    for h in contract.holes:
        fp = footprint(board, h['ref'])
        dx, dy = fp['position'][0] - h['xy'][0], fp['position'][1] - h['xy'][1]
        npth = [p for p in fp['pads'] if p['type'] == 'np_thru_hole']
        zone = next((z for z in board['zones'] if z['rule_area'] and z['name'] == contract.keepout['rule_area_name_prefix'] + h['ref']), None)
        min_r = None
        if zone:
            outline = Polygon(zone['outline'][0])
            min_r = outline.exterior.distance(Point(h['xy']))
        cad = contract.to_cad(*h['xy'])
        plate_hole_present = plate.contains(Point(h['xy']).buffer(contract.plate['mount_hole_diameter'] / 2 + 0.01, quad_segs=QUAD_SEGS)) is False
        row = {'reference': h['ref'], 'contract_xy_mm': h['xy'], 'pcb_footprint_xy_mm': [r6(c) for c in fp['position']],
               'pcb_npth_drill_mm': npth[0]['drill'] if npth else None, 'cad_xy_mm': [r6(c) for c in cad],
               'rule_area': zone['name'] if zone else None, 'rule_area_layers': zone['layers'] if zone else None,
               'rule_area_min_boundary_radius_mm': r6(min_r) if min_r is not None else None,
               'plate_mount_hole_present': plate_hole_present}
        require(abs(dx) < 1e-6 and abs(dy) < 1e-6, f"{h['ref']} PCB position differs from contract")
        require(len(npth) == 1 and abs(npth[0]['drill'] - contract.pcb['drill']) < 1e-6, f"{h['ref']} NPTH drill")
        require(zone is not None and set(contract.keepout['layers']) <= set(zone['layers']), f"{h['ref']} rule-area layers")
        require(min_r is not None and min_r >= contract.keepout['minimum_inscribed_radius_mm'] - 1e-6, f"{h['ref']} rule-area radius")
        require(plate_hole_present, f"{h['ref']} plate hole")
        holes.append(row)

    keepout_screen = []
    r = contract.pcb['keepout_diameter'] / 2
    for h in contract.holes:
        disc = Point(h['xy']).buffer(r, quad_segs=QUAD_SEGS)
        inside = []
        for layer in contract.keepout['layers']:
            for n, g in layer_fills(board, layer):
                if g.intersection(disc).area > EPS:
                    inside.append(f'{layer} fill {n}')
            inside += [f"{layer} track {t['net']}" for t in board['tracks'] if t['layer'] == layer and t['geom'].intersects(disc)]
        inside += [f"via {v['net']}" for v in board['vias'] if v['geom'].intersects(disc)]
        inside += [f"pad {p['ref']}.{p['number']}" for p in board['pads']
                   if p['ref'] != h['ref'] and p['type'] != 'np_thru_hole' and p['geom'].intersects(disc)]
        keepout_screen.append({'reference': h['ref'], 'copper_items_intersecting_keepout': sorted(set(inside))})
        require(not inside, f"{h['ref']} copper inside keepout: {inside}")

    patches = patch_analysis(contract, board, plate)
    for p in patches:
        require(p['outside_plate_mm2'] < 1e-8, f"{p['patch']} outside plate")
        require(p['thermal_via_annulus_coverage_after_registration_mm'] > 0, f"{p['patch']} via coverage")

    reliefs = []
    for ref in RELIEF_CONNECTORS:
        pads = [p for p in board['pads'] if p['ref'] == ref and p['type'] == 'thru_hole']
        shape = unary_union([p['geom'] for p in pads])
        clearance = plate.distance(shape)
        reliefs.append({'reference': ref, 'pth_pads': len(pads), 'plate_to_actual_PTH_pad_copper_mm': r6(clearance),
                        'required_min_mm': RELIEF_MIN_CLEARANCE_MM})
        require(clearance >= RELIEF_MIN_CLEARANCE_MM - 1e-9, f'{ref} relief clearance {clearance:.3f}')

    probe_row = []
    for ref in ('P1', 'TP3', 'TP4', 'TP5'):
        fp = next((f for f in board['footprints'] if f['ref'] == ref), None)
        if fp:
            shape = unary_union([p['geom'] for p in fp['pads']])
            probe_row.append({'reference': ref, 'pad_layers': sorted({l for p in fp['pads'] for l in p['layers']}),
                              'xy_distance_plate_to_pad_mm': r6(plate.distance(shape))})

    head_d = contract.pcb['hardware_envelope_diameter']
    min_gap = contract.plate['minimum_measured_unpadded_conductor_clearance']
    heads = []
    for ref, role in EXISTING_SUPPORTS.items():
        fp = footprint(board, ref)
        gap = plate.distance(Point(fp['position']).buffer(head_d / 2, quad_segs=QUAD_SEGS))
        heads.append({'reference': ref, 'role': role, 'xy_mm': list(fp['position']), 'assumed_head_envelope_diameter_mm': head_d,
                      'plate_edge_gap_mm': r6(gap), 'required_min_mm': min_gap})
        require(gap >= min_gap - 1e-9, f'{ref} head gap {gap:.3f}')

    stop = contract.mount['custom_stop']
    hole_max_r = (contract.plate['mount_hole_diameter'] + contract.plate['mount_hole_tolerance_plus']) / 2
    no_mounts = contract.plate_geom(mounts=False)
    allowances = {
        'maximum_stop_to_plate_hole_eccentricity': contract.mount['maximum_stop_to_plate_hole_eccentricity'],
        'plate_profile_tolerance': contract.plate['profile_tolerance'],
        'local_stop_contact_face_edge_break_max': contract.plate['local_stop_contact_face_edge_break_max'],
        'plate_hole_true_position_radius': contract.plate['hole_true_position_diameter'] / 2,
    }
    seats = []
    for h in contract.holes:
        c = Point(h['xy'])
        ring = c.buffer(stop['flange_od'] / 2, quad_segs=QUAD_SEGS).difference(c.buffer(hole_max_r, quad_segs=QUAD_SEGS))
        missing = ring.difference(plate).area
        margin = no_mounts.boundary.distance(c) - stop['flange_od'] / 2
        seats.append({'hole': h['ref'], 'stop_flange_od_mm': stop['flange_od'], 'stop_seat_missing_area_mm2': r6(missing),
                      'nominal_flange_edge_to_nearest_plate_edge_mm': r6(margin),
                      'margin_after_linear_sum_of_listed_allowances_mm': r6(margin - sum(allowances.values()))})
        require(missing < 1e-7, f"{h['ref']} stop seat incomplete")
    require(stop['flange_od'] <= contract.pcb['keepout_diameter'], 'stop flange exceeds copper keepout')
    require(contract.mount['front_washer']['od'] <= contract.pcb['hardware_envelope_diameter'], 'front washer exceeds envelope')

    area = plate.area
    volume = cad_check['plate_volume_mm3']
    lands = sorted(p['nominal_plate_edge_or_witness_land_mm'] for p in patches)
    result = {
        'schema_version': 1,
        'revision': contract.revision,
        'status': 'PASS - nominal 2D geometric screen of saved files only' if not failures else 'FAIL',
        'failures': failures,
        'scope': ('Contract plate geometry against the saved final Board B: PTH pad copper, H1-H7 footprint positions, '
                  'H8-H11 footprints and PD15_COOLER_* rule-area outlines, and cached native filled polygons. '
                  'Existing heads use the contract hardware envelope diameter.'),
        'cooler_holes': holes,
        'keepout_copper_screen': keepout_screen,
        'patches': [{k: v for k, v in p.items() if not k.startswith('_')} for p in patches],
        'minimum_patch_plate_edge_or_witness_land_mm': lands[0],
        'through_hole_reliefs': reliefs,
        'minimum_relief_clearance_mm': min(r['plate_to_actual_PTH_pad_copper_mm'] for r in reliefs),
        'probe_row_informational': probe_row,
        'existing_heads': heads,
        'mount_seats': seats,
        'mount_seat_allowances_mm': allowances,
        'plate': {
            'net_area_mm2': r6(area),
            'contract_plate_upper_area_mm2': contract.thermal['plate_upper_area_mm2'],
            'area_delta_vs_contract_mm2': r6(area - contract.thermal['plate_upper_area_mm2']),
            'thickness_mm': contract.plate['thickness'],
            'step_solid_volume_mm3': r6(volume),
            'density_g_cm3': ALUMINIUM_DENSITY_G_CM3,
            'nominal_mass_g': r6(volume * ALUMINIUM_DENSITY_G_CM3 / 1000),
        },
        'not_proven': ['Native KiCad DRC, refill and connectivity (recorded separately)',
                       'Actual solder fillet and lead-tail envelopes', 'Existing screw-head dimensions (envelope assumed)',
                       'Physical insulation, contact, gap, bow, retention and registration',
                       'Thermal performance'],
    }
    return result, patches


def thermal_table(contract, area_mm2):
    t = contract.thermal
    eps, h, amb = t['emissivity'], t['natural_convection_h_W_m2K'], t['ambient_C'] + 273.15
    sigma = 5.670374419e-8
    a = area_mm2 * 1e-6
    rows = []
    for contract_row in t['rows']:
        q = contract_row['heat_into_plate_W']
        lo, hi = amb, 1000.0
        for _ in range(100):
            tp = (lo + hi) / 2
            if a * (h * (tp - amb) + eps * sigma * (tp**4 - amb**4)) < q:
                lo = tp
            else:
                hi = tp
        calc = (lo + hi) / 2 - 273.15
        rows.append({'heat_into_plate_W': q, 'plate_temperature_C': round(calc, 3),
                     'contract_recorded_C': contract_row['plate_temperature_C'],
                     'matches_contract_to_0.1C': abs(round(calc, 1) - contract_row['plate_temperature_C']) < 1e-9})
    p = contract.pad
    return {
        'schema_version': 1,
        'revision': contract.revision,
        'status': t['status'],
        'label': 'CALCULATED SENSITIVITY, NOT PREDICTION OR MEASUREMENT',
        'assumptions_from_contract_thermal_screen': {k: v for k, v in t.items() if k != 'rows'},
        'plate_net_area_used_mm2': round(area_mm2, 6),
        'rows': rows,
        'pad_strain_envelope_percent': {
            'least': round((1 - p['installed_gap_max'] / p['incoming_local_thickness_min']) * 100, 3),
            'most': round((1 - p['installed_gap_min'] / p['incoming_local_thickness_max']) * 100, 3),
            'nominal_at_mid_gap': round((1 - (p['installed_gap_min'] + p['installed_gap_max']) / 2 / p['nominal_thickness']) * 100, 3),
        },
        'pad_total_nominal_area_mm2': round(len(p['patches']) * p['cut_size'][0] * p['cut_size'][1], 3),
    }


def keepout_center_check(contract):
    """Pure contract self-check used by the tests."""
    k = contract.keepout
    return k['polygon_circumradius_mm'] * math.cos(math.pi / k['polygon_vertices'])
