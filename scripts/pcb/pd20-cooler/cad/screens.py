"""Geometric screens, mount-site survey, compression and thermal sensitivity for PD20-Cooler-A1.

Inputs are the contract and the parsed saved PCB files. These are nominal screens of
saved geometry and calculated sensitivities; they do not replace native KiCad DRC,
refill or connectivity, and they do not qualify physical fit, insulation, compression
or temperature.
"""
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree

from cooler_common import ALUMINIUM_DENSITY_G_CM3, QUAD_SEGS
from pcb_geometry import footprint, layer_fills, on_layer, polygons

RELIEF_CONNECTORS = ('J5', 'J6', 'J7', 'J10', 'J11')
RELIEF_MIN_CLEARANCE_MM = 2.0
INPUT_MODULE_HOLES = ('H1', 'H2', 'H3')
# Project assumption for Board P r3 stack screw heads on the B20 rear (no supplier envelope selected).
EXISTING_HEAD_DIAMETER_MM = 6.0
# Minimum front envelope of any through-board fastener: an M2 pan head (Ø3.5) plus 0.25 mm placement allowance.
SURVEY_MIN_FRONT_ENVELOPE_MM = 4.0
SURVEY_PD15_FRONT_ENVELOPE_MM = 6.0
SURVEY_STEP_MM = 0.5
# Candidate hole centres keep the corner supports' 4 mm edge setback.
SURVEY_EDGE_SETBACK_MM = 4.0
EPS = 1e-6


def r6(v):
    return round(float(v), 6)


def device_thermal_holes(board, ref, net):
    return sorted((p for p in board['pads'] if p['ref'] == ref and p['type'] == 'thru_hole' and p['net'] == net),
                  key=lambda p: p['position'])


def patch_analysis(contract, board, plate):
    expected = contract.data['preserved_layout']['thermal_via_arrays']
    reg = contract.plate['maximum_assembly_registration_radial']
    b_fills = layer_fills(board, 'B.Cu')
    rows = []
    for patch in contract.pad['patches']:
        poly = contract.patch_poly(patch)
        net = patch['net']
        ref = contract.device_ref(patch)
        holes = device_thermal_holes(board, ref, net)
        if len(holes) != expected[ref]:
            raise ValueError(f'{ref}: {len(holes)} thermal holes on {net}, contract preserves {expected[ref]}')
        parts = [q for n, g in b_fills if n == net for q in polygons(g)]
        connected = [q for q in parts if any(q.intersects(h['geom']) for h in holes)]
        connected_geom = unary_union(connected).intersection(poly) if connected else poly.difference(poly)
        others = [q for q in parts if not any(q.equals(c) for c in connected)]
        islands = unary_union(others).intersection(poly) if others else None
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
        same_net_vias = sum(1 for v in board['vias'] if v['net'] == net and v['geom'].intersects(poly))
        ink = [{'text': t['text'], 'approximate_area_mm2': r6(t['geom'].intersection(poly).area)}
               for t in board['texts'] if t['layer'] == 'B.SilkS' and t['geom'].intersects(poly)]
        coverage = min(poly.exterior.distance(Point(h['position'])) - max(h['size']) / 2 for h in holes)
        rows.append({
            'patch': patch['id'], 'device': ref, 'description': patch['device'], 'net': net,
            'center_mm': patch['center'], 'bounds_mm': [r6(c) for c in poly.bounds],
            'device_thermal_holes': len(holes),
            'connected_rear_fill_in_patch_mm2': r6(connected_geom.area),
            'unconnected_same_net_fill_in_patch_mm2': r6(islands.area) if islands is not None else 0.0,
            'same_net_vias_under_patch': same_net_vias,
            'unrelated_conductors_under_patch': unrelated,
            'rear_silkscreen_text_under_patch': ink,
            'outside_plate_mm2': r6(poly.difference(plate).area),
            'nominal_plate_edge_or_witness_land_mm': r6(poly.distance(plate.boundary)),
            'thermal_hole_land_coverage_nominal_mm': r6(coverage),
            'thermal_hole_land_coverage_after_registration_mm': r6(coverage - reg),
            '_geom': {'patch': poly, 'connected': connected_geom, 'holes': holes, 'unrelated': unrelated_geoms},
        })
    return rows


def geometric_screen(contract, board, plate, cad_check):
    failures = []

    def require(ok, text):
        if not ok:
            failures.append(text)

    holes = []
    for h in contract.holes:
        fp = footprint(board, h['ref'])
        npth = [p for p in fp['pads'] if p['type'] == 'np_thru_hole']
        zone = next((z for z in board['zones'] if z['rule_area'] and z['name'] == contract.keepout['rule_area_name_prefix'] + h['ref']), None)
        min_r = Polygon(zone['outline'][0]).exterior.distance(Point(h['xy'])) if zone else None
        plate_hole = not plate.contains(Point(h['xy']).buffer(contract.plate['mount_hole_diameter'] / 2 + 0.01, quad_segs=QUAD_SEGS))
        row = {'reference': h['ref'], 'role': h['role'], 'contract_xy_mm': h['xy'], 'pcb_footprint_xy_mm': [r6(c) for c in fp['position']],
               'pcb_footprint': fp['lib_id'], 'pcb_npth_drill_mm': npth[0]['drill'] if npth else None,
               'cad_xy_mm': [r6(c) for c in contract.to_cad(*h['xy'])],
               'rule_area': zone['name'] if zone else None, 'rule_area_layers': zone['layers'] if zone else None,
               'rule_area_keepout': zone.get('keepout') if zone else None,
               'rule_area_min_boundary_radius_mm': r6(min_r) if min_r is not None else None, 'plate_mount_hole_present': plate_hole}
        require(math.dist(fp['position'], h['xy']) < 1e-6, f"{h['ref']} PCB position differs from contract")
        require(fp['lib_id'] == 'zudo-pd:MountingHole_HC11_3mm', f"{h['ref']} support footprint changed")
        require(len(npth) == 1 and abs(npth[0]['drill'] - contract.pcb['hole_diameter']) < 1e-6, f"{h['ref']} NPTH drill")
        require(zone is not None and sorted(zone['layers']) == sorted(contract.keepout['layers']), f"{h['ref']} rule-area layers")
        require(min_r is not None and min_r >= contract.keepout['minimum_inscribed_radius_mm'] - 1e-6, f"{h['ref']} rule-area radius")
        require(plate_hole, f"{h['ref']} plate hole")
        holes.append(row)

    keepout_screen = []
    r = contract.pcb['keepout_diameter'] / 2
    for h in contract.holes:
        disc = Point(h['xy']).buffer(r, quad_segs=QUAD_SEGS)
        inside = []
        for layer in contract.keepout['layers']:
            inside += [f'{layer} fill {n}' for n, g in layer_fills(board, layer) if g.intersection(disc).area > EPS]
            inside += [f"{layer} track {t['net']}" for t in board['tracks'] if t['layer'] == layer and t['geom'].intersects(disc)]
        inside += [f"via {v['net']}" for v in board['vias'] if v['geom'].intersects(disc)]
        inside += [f"pad {p['ref']}.{p['number']}" for p in board['pads'] if p['type'] != 'np_thru_hole' and p['geom'].intersects(disc)]
        nearest = min([v['geom'].distance(Point(h['xy'])) for v in board['vias']] +
                      [t['geom'].distance(Point(h['xy'])) for t in board['tracks']])
        keepout_screen.append({'reference': h['ref'], 'layers': contract.keepout['layers'],
                               'copper_items_intersecting_keepout': sorted(set(inside)),
                               'nearest_track_or_via_edge_mm': r6(nearest)})
        require(not inside, f"{h['ref']} copper inside keepout: {inside}")

    patches = patch_analysis(contract, board, plate)
    for p in patches:
        require(p['outside_plate_mm2'] < 1e-8, f"{p['patch']} outside plate")
        require(p['thermal_hole_land_coverage_after_registration_mm'] > 0, f"{p['patch']} thermal-hole coverage")

    reliefs = []
    for ref in RELIEF_CONNECTORS:
        pads = [p for p in board['pads'] if p['ref'] == ref and p['type'] == 'thru_hole']
        clearance = plate.distance(unary_union([p['geom'] for p in pads]))
        reliefs.append({'reference': ref, 'pth_pads': len(pads), 'plate_to_actual_PTH_pad_copper_mm': r6(clearance),
                        'required_min_mm': RELIEF_MIN_CLEARANCE_MM})
        require(clearance >= RELIEF_MIN_CLEARANCE_MM - 1e-9, f'{ref} relief clearance {clearance:.3f}')

    covered_pth = []
    patch_union = unary_union([contract.patch_poly(p) for p in contract.pad['patches']])
    for p in board['pads']:
        if p['type'] == 'thru_hole' and p['ref'] not in RELIEF_CONNECTORS and p['geom'].intersects(plate):
            covered_pth.append({'pad': f"{p['ref']}.{p['number']}", 'net': p['net'], 'drill_mm': p['drill'],
                                'under_pad_patch': p['geom'].within(patch_union)})

    min_gap = contract.plate['minimum_measured_unpadded_conductor_clearance']
    heads = []
    for ref in INPUT_MODULE_HOLES:
        fp = footprint(board, ref)
        gap = plate.distance(Point(fp['position']).buffer(EXISTING_HEAD_DIAMETER_MM / 2, quad_segs=QUAD_SEGS))
        heads.append({'reference': ref, 'role': 'Board P r3 stack screw', 'xy_mm': list(fp['position']),
                      'assumed_head_envelope_diameter_mm': EXISTING_HEAD_DIAMETER_MM, 'plate_edge_gap_mm': r6(gap), 'required_min_mm': min_gap})
        require(gap >= min_gap - 1e-9, f'{ref} head gap {gap:.3f}')

    stop, m = contract.mount['custom_stop'], contract.mount
    hole_max_r = (contract.plate['mount_hole_diameter'] + contract.plate['mount_hole_tolerance_plus']) / 2
    no_mounts = contract.plate_geom(mounts=False)
    seats = []
    for h in contract.holes:
        c = Point(h['xy'])
        rings = {'stop_od': stop['od'], 'washer_od': m['washer_od']}
        row = {'hole': h['ref']}
        for key, od in rings.items():
            ring = c.buffer(od / 2, quad_segs=QUAD_SEGS).difference(c.buffer(hole_max_r, quad_segs=QUAD_SEGS))
            row[f'{key}_seat_missing_area_mm2'] = r6(ring.difference(plate).area)
            row[f'{key}_edge_to_nearest_plate_edge_mm'] = r6(no_mounts.boundary.distance(c) - od / 2)
            require(ring.difference(plate).area < 1e-7, f"{h['ref']} {key} seat incomplete")
        seats.append(row)
    require(stop['od'] <= contract.pcb['rear_stop_envelope_diameter'] + 1e-9, 'stop exceeds rear envelope')
    require(stop['bore'] > contract.pcb['hole_diameter'], 'stop bore must pass the M3 screw')
    require(stop['height'] >= min_gap, 'stop height below the unpadded clearance')

    area = plate.area
    volume = cad_check['plate_volume_mm3']
    return {
        'schema_version': 1, 'revision': contract.revision,
        'status': 'PASS - nominal 2D geometric screen of saved files only' if not failures else 'FAIL',
        'failures': failures,
        'scope': ('Contract plate geometry against the saved final B20: PTH pad copper, H1-H7 footprint positions, '
                  'PD20_COOLER_* rule-area outlines and cached native filled polygons on all four copper layers.'),
        'cooler_mounts': holes,
        'keepout_copper_screen': keepout_screen,
        'patches': [{k: v for k, v in p.items() if not k.startswith('_')} for p in patches],
        'through_hole_reliefs': reliefs,
        'minimum_relief_clearance_mm': min(x['plate_to_actual_PTH_pad_copper_mm'] for x in reliefs),
        'pth_under_plate_outside_reliefs': covered_pth,
        'input_module_heads': heads,
        'mount_seats': seats,
        'nominal_unpadded_rear_gap_mm': stop['height'],
        'plate': {'net_area_mm2': r6(area), 'thickness_mm': contract.plate['thickness'], 'step_solid_volume_mm3': r6(volume),
                  'density_g_cm3': ALUMINIUM_DENSITY_G_CM3, 'nominal_mass_g': r6(volume * ALUMINIUM_DENSITY_G_CM3 / 1000)},
        'not_proven': ['Native KiCad DRC, refill and connectivity (recorded separately)',
                       'Actual solder fillet, via-in-pad solder and lead-tail envelopes',
                       'Existing Board P r3 stack screw-head dimensions (envelope assumed)',
                       'Physical insulation, contact, gap, bow, retention and registration', 'Thermal performance'],
    }, patches


def courtyard_polygons(board, side='F.CrtYd'):
    shapes = []
    for fp in board['footprints']:
        lines = [g for g in fp['graphics'] if g['layer'] == side]
        if not lines:
            continue
        segs = [LineString(g['points']) for g in lines if len(g['points']) >= 2]
        polys = list(polygonize(unary_union(segs)))
        geom = unary_union(polys) if polys else box(*fp['courtyard_bbox'])
        shapes.append((fp['ref'], geom))
    return shapes


def mount_site_survey(contract, board):
    """Front-face clearance map: where could any through-board fastener's front hardware sit?"""
    obstacles = courtyard_polygons(board)
    for z in board['zones']:
        if z['rule_area'] and z['name'] and z['name'].startswith('BOARD_P_R3'):
            obstacles.append((z['name'], Polygon(z['outline'][0])))
    tree = STRtree([g for _, g in obstacles])
    x0, y0, x1, y1 = contract.bounds
    grid = []
    xs = np.arange(x0 + SURVEY_EDGE_SETBACK_MM, x1 - SURVEY_EDGE_SETBACK_MM + 1e-9, SURVEY_STEP_MM)
    ys = np.arange(y0 + SURVEY_EDGE_SETBACK_MM, y1 - SURVEY_EDGE_SETBACK_MM + 1e-9, SURVEY_STEP_MM)
    for y in ys:
        row = []
        for x in xs:
            pt = Point(float(x), float(y))
            idx = tree.nearest(pt)
            row.append(obstacles[int(idx)][1].distance(pt))
        grid.append(row)
    grid = np.array(grid)

    copper = [(f"track {t['layer']} {t['net']}", t['net'], t['geom']) for t in board['tracks']]
    copper += [(f"via {v['net']}", v['net'], v['geom']) for v in board['vias']]
    copper += [(f"pad {p['ref']}.{p['number']}", p['net'], p['geom']) for p in board['pads'] if p['type'] != 'np_thru_hole']
    ctree = STRtree([g for _, _, g in copper])
    keep_r = contract.pcb['keepout_diameter'] / 2

    def intruders(pt):
        disc = pt.buffer(keep_r, quad_segs=16)
        return sorted({copper[int(i)][0] for i in ctree.query(disc) if copper[int(i)][2].intersects(disc)})

    def regions(threshold):
        free = grid >= threshold / 2
        seen = np.zeros_like(free)
        out = []
        for i in range(free.shape[0]):
            for j in range(free.shape[1]):
                if not free[i, j] or seen[i, j]:
                    continue
                stack, cells = [(i, j)], []
                seen[i, j] = True
                while stack:
                    a, b = stack.pop()
                    cells.append((a, b))
                    for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        u, v = a + da, b + db
                        if 0 <= u < free.shape[0] and 0 <= v < free.shape[1] and free[u, v] and not seen[u, v]:
                            seen[u, v] = True
                            stack.append((u, v))
                pts = [(float(xs[b]), float(ys[a])) for a, b in cells]
                scored = []
                for pt in pts:
                    items = intruders(Point(pt))
                    non_stitch = [x for x in items if x != 'via GND']
                    scored.append((len(non_stitch), len(items), pt, items))
                best = min(scored)
                near_support = min(math.dist(pt, h['xy']) for pt in pts for h in contract.holes)
                out.append({'cells': len(cells), 'bounds_mm': [r6(min(p[0] for p in pts)), r6(min(p[1] for p in pts)),
                                                               r6(max(p[0] for p in pts)), r6(max(p[1] for p in pts))],
                            'nearest_corner_support_mm': r6(near_support),
                            'best_centre_mm': [r6(best[2][0]), r6(best[2][1])],
                            'best_centre_copper_in_keepout': best[3],
                            'best_centre_needs_only_gnd_stitch_removal': best[0] == 0,
                            'within_15mm_of_a_corner_support': near_support <= 15.0})
        return sorted(out, key=lambda r: (r['bounds_mm'][1], r['bounds_mm'][0]))

    minimal, pd15 = regions(SURVEY_MIN_FRONT_ENVELOPE_MM), regions(SURVEY_PD15_FRONT_ENVELOPE_MM)
    interior_feasible = sorted(r['bounds_mm'] for r in minimal
                               if r['best_centre_needs_only_gnd_stitch_removal'] and not r['within_15mm_of_a_corner_support'])
    if interior_feasible:
        interpretation = ('UNEXPECTED: interior front-clear regions need only GND stitching-via removal: '
                          f'{interior_feasible}. Re-evaluate dedicated mounts before adopting the shared-corner design.')
    else:
        interpretation = ('Every region whose best centre needs no more than GND stitching-via removal lies within 15 mm of a '
                          'corner support. Every interior region intersects component pads or signal/power copper (for example '
                          'J5, VIN, protection, discharge and sensing nets) inside the exclusion, so a dedicated interior mount '
                          'would need a reroute or placement change outside a bounded cooler edit. PD20-Cooler-A1 therefore '
                          'shares the four corner supports.')
    return {
        'schema_version': 1, 'revision': contract.revision, 'pcb_sha256': board['sha256'],
        'question': 'Where can the front-face hardware of any through-board cooler fastener sit on the saved B20?',
        'method': (f'Candidate hole centres on a {SURVEY_STEP_MM} mm grid at least {SURVEY_EDGE_SETBACK_MM} mm inside the outline; distance to the union of every '
                   'footprint F.CrtYd polygon and the BOARD_P_R3_C3_KEEPOUT area (Board P r3 C3 hangs there, 11.1 mm above).'),
        'envelopes_mm': {'minimum_m2_pan_head_plus_placement': SURVEY_MIN_FRONT_ENVELOPE_MM,
                         'pd15_a1_front_hardware_envelope': SURVEY_PD15_FRONT_ENVELOPE_MM},
        'obstacles': len(obstacles),
        'free_regions_minimum_envelope': minimal,
        'free_regions_pd15_envelope': pd15,
        'copper_rule': f'Copper inside a Ø{2 * keep_r:g} mm circle on any layer (tracks, vias, non-NPTH pads; pours excluded because they refill).',
        'interpretation': interpretation,
        'interior_regions_feasible_with_stitch_removal_only': interior_feasible,
        '_grid': {'xs': xs, 'ys': ys, 'distance': grid},
    }


def _ritz(contract, E_mpa, loads, uniform_n=0.0, order=12):
    """Kirchhoff plate deflection (mm) of the B20 outline on point supports at the four mounts, Rayleigh-Ritz."""
    x0, y0, x1, y1 = contract.bounds
    nu, t = contract.compression['poisson_ratio'], contract.pcb['thickness']
    D = E_mpa * t ** 3 / (12 * (1 - nu ** 2))
    basis = [(i, j) for i in range(order + 1) for j in range(order + 1 - i)]
    cx, cy, sx, sy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    g, w = np.polynomial.legendre.leggauss(24)
    X, Y = np.meshgrid(cx + sx * g, cy + sy * g, indexing='ij')
    W = np.outer(w, w) * sx * sy

    def d(p, k, z, s):
        return 0 * z if k > p else math.factorial(p) / math.factorial(p - k) * z ** (p - k) / s ** k

    def phi(i, j, x, y, dx=0, dy=0):
        return d(i, dx, (x - cx) / sx, sx) * d(j, dy, (y - cy) / sy, sy)
    pxx = np.array([phi(i, j, X, Y, 2, 0) for i, j in basis])
    pyy = np.array([phi(i, j, X, Y, 0, 2) for i, j in basis])
    pxy = np.array([phi(i, j, X, Y, 1, 1) for i, j in basis])
    e = lambda a, b: np.einsum('aij,bij,ij->ab', a, b, W)  # noqa: E731
    K = D * (e(pxx, pxx) + e(pyy, pyy) + nu * (e(pxx, pyy) + e(pyy, pxx)) + 2 * (1 - nu) * e(pxy, pxy))
    f = np.zeros(len(basis))
    for (x, y), F in loads:
        f += F * np.array([phi(i, j, x, y) for i, j in basis])
    if uniform_n:
        f += uniform_n / ((x1 - x0) * (y1 - y0)) * np.einsum('aij,ij->a', np.array([phi(i, j, X, Y) for i, j in basis]), W)
    C = np.array([[phi(i, j, x, y) for i, j in basis] for x, y in (h['xy'] for h in contract.holes)])
    A = np.block([[K, C.T], [C, np.zeros((len(C), len(C)))]])
    sol = np.linalg.solve(A, np.concatenate([f, np.zeros(len(C))]))[:len(basis)]
    return lambda x, y: float(sum(a * phi(i, j, x, y) for a, (i, j) in zip(sol, basis)))


def compression_screen(contract):
    """Interior pad gap with the PCB carried only at H4-H7; the plate is treated as rigid relative to the PCB.

    Sweeps FR-4 modulus, board weight, pad modulus (0.5x-2x typical), incoming pad thickness, stop height and
    tolerance, initial PCB bow/twist and plate flatness, and a Board P-stiffened P3 case. For each case it records
    which stop of the selectable set would put the local gaps in the window; the window itself is accepted only by
    the measured W1/W3 gaps.
    """
    p, s, cm = contract.pad, contract.mount['custom_stop'], contract.compression
    centers = [tuple(q['center']) for q in p['patches']]
    ids = [q['id'] for q in p['patches']]
    area = p['cut_size'][0] * p['cut_size'][1]
    lo_w, hi_w = p['installed_gap_min'], p['installed_gap_max']
    flat = cm['initial_pcb_flatness_allowance_mm'] + cm['plate_flatness_allowance_mm']
    x0, y0, x1, y1 = contract.bounds
    probe = [(x, y) for x in np.linspace(x0, x1, 23) for y in np.linspace(y0, y1, 20)]
    cases = []
    for E in cm['fr4_flexural_modulus_GPa']:
        unit = [_ritz(contract, E * 1000, [(c, 1.0)]) for c in centers]
        Cfull = np.array([[unit[j](*centers[i]) for j in range(len(centers))] for i in range(len(centers))])
        bow_unit = [[u(*q) for q in probe] for u in unit]
        for weight in cm['board_assembly_weight_N']:
            wg = _ritz(contract, E * 1000, [], uniform_n=weight)
            wgv_full = np.array([wg(*c) for c in centers])
            for stiff in (False, True):
                Cm, wgv = Cfull.copy(), wgv_full.copy()
                if stiff:
                    i3 = ids.index('P3')
                    Cm[i3, :] = 0.0
                    wgv[i3] = 0.0
                for factor in cm['pad_modulus_factors']:
                    E_pad = p['typical_youngs_modulus_kPa'] * 1e-3 * factor
                    for t0 in (p['incoming_local_thickness_min'], p['nominal_thickness'], p['incoming_local_thickness_max']):
                        for stop in s['selectable_heights']:
                            for sign in (-1, 1):
                                g = stop + sign * s['height_tolerance']
                                k = E_pad * area / t0
                                F = np.clip(np.linalg.solve(np.eye(len(centers)) + k * Cm, k * (t0 - g - wgv)), 0, None)
                                wv = Cm @ F + wgv
                                gaps = g + wv
                                bow = max(sum(F[j] * bow_unit[j][n] for j in range(len(centers))) for n in range(len(probe)))
                                cases.append({'fr4_E_GPa': E, 'board_weight_N': weight, 'board_p_stiffened_p3': stiff,
                                              'pad_modulus_factor': factor, 'pad_free_mm': t0, 'selected_stop_mm': stop, 'stop_tolerance_sign': sign, 'stop_mm': r6(g),
                                              'local_gap_mm': {i: r6(v) for i, v in zip(ids, gaps)},
                                              'local_gap_with_flatness_mm': {i: [r6(v - flat), r6(v + flat)] for i, v in zip(ids, gaps)},
                                              'pad_force_N': {i: r6(v) for i, v in zip(ids, F)}, 'total_pad_force_N': r6(F.sum()),
                                              'pad_induced_bow_mm': r6(bow)})
    nominal = [c for c in cases if c['selected_stop_mm'] == s['height']]
    def rng(rows, key):
        vals = [v for r in rows for v in (r[key].values() if isinstance(r[key], dict) else [r[key]])]
        return [r6(min(vals)), r6(max(vals))]
    gap_nominal_stop = rng(nominal, 'local_gap_mm')
    flat_vals = [x for r in nominal for pair in r['local_gap_with_flatness_mm'].values() for x in pair]
    # Coverage: every non-stop combination must have some selectable stop that puts its gaps in the window
    # (flatness excluded: it is what the W1/W3 measurement captures).
    groups = {}
    for c in cases:
        key = (c['fr4_E_GPa'], c['board_weight_N'], c['board_p_stiffened_p3'], c['pad_modulus_factor'], c['pad_free_mm'], c['stop_tolerance_sign'])
        groups.setdefault(key, []).append(c)
    uncovered = [list(k) for k, rows in groups.items()
                 if not any(all(lo_w - 1e-9 <= v <= hi_w + 1e-9 for v in r['local_gap_mm'].values()) for r in rows)]
    single_stop_ok = all(lo_w - 1e-9 <= v <= hi_w + 1e-9 for r in nominal for v in r['local_gap_mm'].values())
    failures, open_items = [], []
    force_max = max(c['total_pad_force_N'] for c in cases)
    bow_range = rng(cases, 'pad_induced_bow_mm')
    limit_bow = contract.mount['maximum_added_board_bow_mm']
    checks = {'gap_window': [lo_w, hi_w], 'stop_alone_gap_mm': [r6(s['height'] - s['height_tolerance']), r6(s['height'] + s['height_tolerance'])],
              'stop_alone_gap_within_window': lo_w <= s['height'] - s['height_tolerance'] and s['height'] + s['height_tolerance'] <= hi_w,
              'calculated_gap_range_nominal_stop_mm': gap_nominal_stop,
              'calculated_gap_range_nominal_stop_with_flatness_mm': [r6(min(flat_vals)), r6(max(flat_vals))],
              'single_stop_satisfies_window_without_flatness': single_stop_ok,
              'stop_set': s['selectable_heights'], 'combinations_evaluated': len(groups), 'combinations_without_a_suitable_stop': uncovered,
              'stop_set_covers_every_combination': not uncovered,
              'maximum_total_force_N': r6(force_max), 'force_within_limit': force_max <= contract.mount['maximum_total_closing_force_N'],
              'pad_induced_bow_range_mm': bow_range, 'bow_limit_mm': limit_bow,
              'bow_within_limit': bow_range[1] <= limit_bow}
    if not checks['stop_alone_gap_within_window']:
        failures.append('stop alone does not put the gap inside the window')
    if not checks['stop_set_covers_every_combination']:
        open_items.append({'id': 'PD20-COOLER-GAP-SPREAD', 'status': 'OPEN owner decision',
                           'detail': f"{len(uncovered)} of {len(groups)} calculated combinations have no selectable stop that puts both P1 and P3 in the window"})
    if not checks['force_within_limit']:
        failures.append('calculated total pad force exceeds the limit')
    if not checks['bow_within_limit']:
        open_items.append({'id': 'PD20-COOLER-BOW', 'status': 'OPEN owner decision',
                           'detail': f"calculated pad-induced bow {bow_range[0]:.3f}-{bow_range[1]:.3f} mm exceeds the {limit_bow:.2f} mm limit"})
    return {
        'schema_version': 1, 'revision': contract.revision, 'status': cm['status'],
        'label': 'CALCULATED SENSITIVITY, NOT MEASUREMENT',
        'method': cm['method'],
        'assumptions': {'pad_typical_youngs_modulus_kPa': p['typical_youngs_modulus_kPa'], 'pad_modulus_factors': cm['pad_modulus_factors'],
                        'pad_modulus_source': 'Henkel TDS typical value at 10 % strain on 1 mm material; not a specification, not a 60 mil curve',
                        'patch_area_mm2': area, 'fr4_flexural_modulus_GPa': cm['fr4_flexural_modulus_GPa'],
                        'poisson_ratio': cm['poisson_ratio'], 'board_assembly_weight_N': cm['board_assembly_weight_N'],
                        'initial_pcb_flatness_allowance_mm': cm['initial_pcb_flatness_allowance_mm'],
                        'plate_flatness_allowance_mm': cm['plate_flatness_allowance_mm'],
                        'board_p_stiffening': cm['board_p_stiffening'],
                        'support_points': [h['ref'] for h in contract.holes], 'plate_rigid_relative_to_pcb': True,
                        'pad_force_linear_in_strain': True},
        'stop_selection': s['selection'],
        'checks': checks, 'failures': failures, 'open_items': open_items, 'cases': cases,
        'limits': ['Pad modulus is swept 0.5x-2x a typical value; real gap pads stiffen with strain and relax with time.',
                   'FR-4 modulus range is a project assumption for a four-layer 1.6 mm board; component stiffening is ignored except the Board P-stiffened P3 case.',
                   'Initial board/plate flatness is an allowance, not a measurement; the installed window is accepted only by the measured W1/W3 gaps.'],
    }


def thermal_table(contract, area_mm2, thermal_check):
    t = contract.thermal
    eps, h, amb = t['emissivity'], t['natural_convection_h_W_m2K'], t['ambient_C'] + 273.15
    sigma = 5.670374419e-8
    a = area_mm2 * 1e-6

    def temperature(q):
        lo, hi = amb, 1000.0
        for _ in range(100):
            tp = (lo + hi) / 2
            if a * (h * (tp - amb) + eps * sigma * (tp ** 4 - amb ** 4)) < q:
                lo = tp
            else:
                hi = tp
        return round((lo + hi) / 2 - 273.15, 1)
    rows = [{'heat_into_plate_W': q, 'basis': 'generic sensitivity step', 'plate_temperature_C': temperature(q)} for q in (1, 2, 3, 4)]
    for case in thermal_check['contract_cases']:
        for rds in ('typ', 'max'):
            key = f'{case}_{rds}_rds'
            loss = thermal_check[key]['board_loss_w']
            neg = thermal_check[key]['stages']['-12']['stage_w']
            rows.append({'heat_into_plate_W': loss, 'basis': f'entire calculated B20 board loss, {key} (upper bound; not all loss reaches the plate)',
                         'plate_temperature_C': temperature(loss)})
            rows.append({'heat_into_plate_W': neg, 'basis': f'-12 V stage loss, {key}', 'plate_temperature_C': temperature(neg)})
    p = contract.pad
    bulk = contract.pad['installed_gap_min'] * 1e-3 / (3.5 * p['cut_size'][0] * p['cut_size'][1] * 1e-6)
    return {
        'schema_version': 1, 'revision': contract.revision, 'status': t['status'],
        'label': 'CALCULATED SENSITIVITY, NOT PREDICTION OR MEASUREMENT',
        'assumptions_from_contract_thermal_screen': t,
        'plate_net_area_used_mm2': round(area_mm2, 6),
        'loss_source': {'path': 'boards/board-b20-draft/thermal-check.json', 'pcb_sha256': thermal_check['input_binding']['inputs_sha256']['pcb'],
                        'note': 'Steady-state desk losses; the 20 ms transient and let-through rows are steady-state bounds at those currents, not transient models.'},
        'rows': rows,
        'pad_bulk_resistance_per_patch_K_per_W': round(bulk, 3),
        'pad_bulk_resistance_basis': 'installed_gap_min / (3.5 W/m·K typical x patch area); contact resistance and 60 mil impedance are unpublished',
        'pad_strain_envelope_percent': {
            'least': round((1 - p['installed_gap_max'] / p['incoming_local_thickness_min']) * 100, 3),
            'most': round((1 - p['installed_gap_min'] / p['incoming_local_thickness_max']) * 100, 3)},
        'limits': ['Plate heat rejection only: the upper face to still air at the stated h and emissivity; edges, underside and enclosure are not credited.',
                   'Rows are heat-in versus plate-temperature cases, not junction predictions.',
                   'The existing B20 desk screen credits only the populated 110 x 85 mm area; this table does not add cooling credit to it.',
                   'No measured temperature exists.'],
    }
