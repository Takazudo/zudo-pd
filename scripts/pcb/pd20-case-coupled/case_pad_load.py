#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = [
#   "shapely==2.1.2",
#   "numpy==2.5.5",
# ]
# ///
"""PD20-Cooler-A1 inner pad gap with the case-pad load of the case-coupled mode added (CALCULATED, NOT MEASUREMENT).

    uv run scripts/pcb/pd20-case-coupled/case_pad_load.py           # write manufacturing/pd20-case-coupled/case-pad-load-case.json
    uv run scripts/pcb/pd20-case-coupled/case_pad_load.py --check   # recompute and compare with the committed record

The A1 compression screen (scripts/pcb/pd20-cooler/cad/screens.py, compression_screen) treats the plate as rigid
and has no load on the plate's outer face. This program adds one load case and nothing else: a pad between the plate
and an enclosure wall, pressing the plate toward B20. It imports the A1 plate solver unchanged, reads every A1 figure
from the A1 contract and the pad figures from the mount envelope program, and never writes an A1 file. With the load
set to zero and the plate rigid it must reproduce the committed A1 screen exactly; that is checked on every run.

The pad part, its modulus, the enclosure and the host are not chosen. Every case-pad figure is ASSUMED.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/pcb/pd20-cooler/cad'))
sys.path.insert(0, str(ROOT / 'scripts/pcb/pd20-mount'))
from cooler_common import Contract  # noqa: E402
from mount_envelope import CASE_PAD_COMPRESSION, CASE_PAD_FREE_THICKNESS_MM  # noqa: E402
from screens import _ritz, compression_screen, r6  # noqa: E402

OUT = ROOT / 'manufacturing/pd20-case-coupled/case-pad-load-case.json'
INPUTS = {
    'cooler_contract': 'boards/board-b20-draft/cooling/mechanical.json',
    'a1_compression_screen': 'manufacturing/pd20-cooler/compression-sensitivity.json',
    'a1_solver': 'scripts/pcb/pd20-cooler/cad/screens.py',
    'a1_contract_reader': 'scripts/pcb/pd20-cooler/cad/cooler_common.py',
    'case_pad_figures': 'scripts/pcb/pd20-mount/mount_envelope.py',
    'mount_envelope_record': 'boards/board-b20-draft/mount-envelope.json',
    'this_program': 'scripts/pcb/pd20-case-coupled/case_pad_load.py',
}
# 6061-T6 handbook elastic constants. ASSUMED: no material certificate or retained source; the contract names the alloy only.
PLATE_E_GPA = 68.9
PLATE_POISSON = 0.33
# Bending stiffness multipliers. 0.75 is an ASSUMED allowance for the minimum 2.9 mm thickness (0.90) and for the six
# through reliefs, which the solid-rectangle plate model does not represent.
PLATE_STIFFNESS_FACTORS = (1.0, 0.75)
# No case-pad part is chosen. The modulus is the inner pad's typical value, swept like the A1 screen sweeps it.
CASE_PAD_MODULUS_FACTORS = (0.5, 1.0, 2.0)
# Board weight acts away from the plate when the component face is down (the A1 assembly and measurement position)
# and toward it when the plate is down. The host orientation is not set, so both are evaluated.
INSTALLED_GRAVITY = {'component_face_down': 1.0, 'plate_down': -1.0}
EPS = 1e-9


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plate_shim(contract, factor):
    """Present the aluminium plate to the A1 solver: its own outline and thickness, the same four support points."""
    t = contract.plate['thickness']
    return SimpleNamespace(bounds=contract.plate['bounds'], compression={'poisson_ratio': PLATE_POISSON},
                           pcb={'thickness': t}, holes=contract.holes), PLATE_E_GPA * 1000 * factor


def probe_points(contract):
    x0, y0, x1, y1 = contract.plate['bounds']
    return [(float(x), float(y)) for x in np.linspace(x0, x1, 23) for y in np.linspace(y0, y1, 20)]


def solve(k, C, drive):
    """Inner pad forces: each patch is a linear spring between plate and board that cannot pull."""
    return np.clip(np.linalg.solve(np.eye(len(drive)) + k * C, k * drive), 0, None)


def build(contract):
    p, s, cm = contract.pad, contract.mount['custom_stop'], contract.compression
    centers = [tuple(q['center']) for q in p['patches']]
    ids = [q['id'] for q in p['patches']]
    n = len(ids)
    patch_area = p['cut_size'][0] * p['cut_size'][1]
    lo_w, hi_w = p['installed_gap_min'], p['installed_gap_max']
    criterion = contract.plate['minimum_measured_unpadded_conductor_clearance']
    probe = probe_points(contract)
    stops_thick_first = sorted(s['selectable_heights'], reverse=True)

    net_area = contract.plate_geom().area
    strain = CASE_PAD_COMPRESSION
    compressed = CASE_PAD_FREE_THICKNESS_MM * (1 - strain)
    case_levels = [{'case_pad_modulus_factor': f,
                    'pressure_kPa': p['typical_youngs_modulus_kPa'] * f * strain,
                    'total_force_N': p['typical_youngs_modulus_kPa'] * 1e-3 * f * strain * net_area}
                   for f in CASE_PAD_MODULUS_FACTORS]

    # Plate fields per stiffness factor: compliance to the inner pad forces and deflection per newton of case-pad load.
    plates = {}
    for pf in PLATE_STIFFNESS_FACTORS:
        shim, E = plate_shim(contract, pf)
        unit = [_ritz(shim, E, [(c, 1.0)]) for c in centers]
        uni = _ritz(shim, E, [], uniform_n=1.0)
        plates[pf] = {'C': np.array([[unit[j](*centers[i]) for j in range(n)] for i in range(n)]),
                      'q': np.array([uni(*c) for c in centers]),
                      'unit_probe': np.array([[u(*q) for q in probe] for u in unit]),
                      'q_probe': np.array([uni(*q) for q in probe]),
                      'q_centre': uni((shim.bounds[0] + shim.bounds[2]) / 2, (shim.bounds[1] + shim.bounds[3]) / 2)}

    rigid_reproduction, cases = [], []
    for E in cm['fr4_flexural_modulus_GPa']:
        unit = [_ritz(contract, E * 1000, [(c, 1.0)]) for c in centers]
        Cfull = np.array([[unit[j](*centers[i]) for j in range(n)] for i in range(n)])
        unit_probe = np.array([[u(*q) for q in probe] for u in unit])
        for weight in cm['board_assembly_weight_N']:
            wg = _ritz(contract, E * 1000, [], uniform_n=weight)
            wg_c, wg_probe = np.array([wg(*c) for c in centers]), np.array([wg(*q) for q in probe])
            for stiff in (False, True):
                Cb, wgv = Cfull.copy(), wg_c.copy()
                if stiff:
                    i3 = ids.index('P3')
                    Cb[i3, :] = 0.0
                    wgv[i3] = 0.0
                for factor in cm['pad_modulus_factors']:
                    E_pad = p['typical_youngs_modulus_kPa'] * 1e-3 * factor
                    for t0 in (p['incoming_local_thickness_min'], p['nominal_thickness'], p['incoming_local_thickness_max']):
                        k = E_pad * patch_area / t0
                        for sign in (-1, 1):
                            # The A1 screen itself: rigid plate, no outer load, component face down.
                            for stop in s['selectable_heights']:
                                g = stop + sign * s['height_tolerance']
                                F = solve(k, Cb, t0 - g - wgv)
                                rigid_reproduction.append((E, weight, stiff, factor, t0, stop, sign,
                                                           {i: r6(v) for i, v in zip(ids, g + Cb @ F + wgv)}))
                            for pf, pl in plates.items():
                                C = Cb + pl['C']
                                # Stop selection as the contract prescribes: thickest first, measured with the
                                # component face down and no case pad; go thinner while a gap exceeds the window.
                                selected, measured = None, None
                                for stop in stops_thick_first:
                                    g = stop + sign * s['height_tolerance']
                                    F0 = solve(k, C, t0 - g - wgv)
                                    measured = g + C @ F0 + wgv
                                    if measured.max() <= hi_w + EPS:
                                        selected = stop
                                        break
                                selectable = selected is not None and measured.min() >= lo_w - EPS
                                row = {'fr4_E_GPa': E, 'board_weight_N': weight, 'board_p_stiffened_p3': stiff,
                                       'pad_modulus_factor': factor, 'pad_free_mm': t0, 'stop_tolerance_sign': sign,
                                       'plate_stiffness_factor': pf,
                                       'selected_stop_mm': selected if selectable else None,
                                       'gap_as_measured_mm': {i: r6(v) for i, v in zip(ids, measured)},
                                       'measured_gaps_in_window': bool(selectable), 'loaded': []}
                                if selectable:
                                    g = selected + sign * s['height_tolerance']
                                    for name, gs in INSTALLED_GRAVITY.items():
                                        for level in [{'case_pad_modulus_factor': 0.0, 'total_force_N': 0.0}] + case_levels:
                                            N = level['total_force_N']
                                            F = solve(k, C, t0 - g - gs * wgv + N * pl['q'])
                                            gaps = g + C @ F + gs * wgv - N * pl['q']
                                            board = F @ unit_probe + gs * wg_probe
                                            plate = N * pl['q_probe'] - F @ pl['unit_probe']
                                            sep = float((g + board - plate).min())
                                            row['loaded'].append({
                                                'installed_gravity': name, 'case_pad_modulus_factor': level['case_pad_modulus_factor'],
                                                'local_gap_mm': {i: r6(v) for i, v in zip(ids, gaps)},
                                                'gap_change_from_measured_mm': {i: r6(v - m) for i, v, m in zip(ids, gaps, measured)},
                                                'gaps_in_window': bool(gaps.min() >= lo_w - EPS and gaps.max() <= hi_w + EPS),
                                                'inner_pad_force_N': {i: r6(v) for i, v in zip(ids, F)},
                                                'minimum_plate_to_board_separation_mm': r6(sep)})
                                cases.append(row)

    # Proof that only the load case was added: the rigid, unloaded rows equal the committed A1 screen.
    committed = json.loads((ROOT / INPUTS['a1_compression_screen']).read_text())
    committed_rows = {(c['fr4_E_GPa'], c['board_weight_N'], c['board_p_stiffened_p3'], c['pad_modulus_factor'], c['pad_free_mm'],
                       c['selected_stop_mm'], c['stop_tolerance_sign']): c['local_gap_mm'] for c in committed['cases']}
    mine = {row[:7]: row[7] for row in rigid_reproduction}
    if mine != committed_rows or compression_screen(contract)['checks'] != committed['checks']:
        raise SystemExit('FAIL: the rigid-plate, unloaded rows do not reproduce manufacturing/pd20-cooler/compression-sensitivity.json')

    def span(values):
        values = list(values)
        return [r6(min(values)), r6(max(values))]

    selectable = [c for c in cases if c['measured_gaps_in_window']]
    flat = cm['initial_pcb_flatness_allowance_mm'] + cm['plate_flatness_allowance_mm']
    results = []
    for name in INSTALLED_GRAVITY:
        for f in (0.0,) + CASE_PAD_MODULUS_FACTORS:
            rows = []
            for c in selectable:
                here = {l['case_pad_modulus_factor']: l for l in c['loaded'] if l['installed_gravity'] == name}
                rows.append((c, here[f], here[0.0]))
            gaps = [v for _, l, _ in rows for v in l['local_gap_mm'].values()]
            nominal_plate = [l for c, l, _ in rows if c['plate_stiffness_factor'] == 1.0]
            results.append({
                'installed_gravity': name, 'case_pad_modulus_factor': f,
                'pressure_kPa': r6(p['typical_youngs_modulus_kPa'] * f * strain),
                'total_case_pad_force_N': r6(p['typical_youngs_modulus_kPa'] * 1e-3 * f * strain * net_area),
                'local_gap_range_mm': span(gaps),
                'gap_change_from_case_pad_alone_mm': {i: span(l['local_gap_mm'][i] - z['local_gap_mm'][i] for _, l, z in rows) for i in ids},
                'gap_change_from_measured_mm': {i: span(l['gap_change_from_measured_mm'][i] for _, l, _ in rows) for i in ids},
                'margin_to_window_minimum_mm': r6(min(gaps) - lo_w),
                'margin_to_window_maximum_mm': r6(hi_w - max(gaps)),
                'rows_in_window': [sum(l['gaps_in_window'] for _, l, _ in rows), len(rows)],
                'rows_in_window_nominal_plate_stiffness': [sum(l['gaps_in_window'] for l in nominal_plate), len(nominal_plate)],
                'minimum_plate_to_board_separation_mm': r6(min(l['minimum_plate_to_board_separation_mm'] for _, l, _ in rows)),
                'maximum_inner_pad_total_force_N': r6(max(sum(l['inner_pad_force_N'].values()) for _, l, _ in rows)),
            })
    loaded_levels = [r for r in results if r['case_pad_modulus_factor'] > 0]
    typical = [r for r in loaded_levels if r['case_pad_modulus_factor'] == 1.0]

    def drop(rows, key):
        return -min(v[0] for r in rows for v in r[key].values())
    min_sep = min(r['minimum_plate_to_board_separation_mm'] for r in loaded_levels)
    force_limit = contract.mount['maximum_total_closing_force_N']
    inner_force_max = max(r['maximum_inner_pad_total_force_N'] for r in loaded_levels)

    m = contract.mount
    head = m['washer_thickness'] + m['screw_head_height']
    head_max = head + m['washer_thickness_tolerance']
    stop_area = np.pi / 4 * (s['od'] ** 2 - s['bore'] ** 2)
    max_force = max(l['total_force_N'] for l in case_levels)
    window_holds = all(r['rows_in_window'][0] == r['rows_in_window'][1] for r in loaded_levels)
    typical_holds = all(r['rows_in_window'][0] == r['rows_in_window'][1] for r in typical)

    def needed(rows):
        return [r6(lo_w + drop(rows, 'gap_change_from_measured_mm')), hi_w]
    checks = {
        'gap_window_mm': [lo_w, hi_w], 'window_width_mm': r6(hi_w - lo_w),
        'rigid_unloaded_rows_reproduce_a1_screen': True,
        'combinations_evaluated': len(cases),
        'combinations_with_measured_gaps_in_window': len(selectable),
        'combinations_without_a_suitable_stop_before_load': len(cases) - len(selectable),
        'inner_gap_window_holds_under_case_pad_load': window_holds,
        'inner_gap_window_holds_at_typical_case_pad_modulus': typical_holds,
        'rows_in_window_at_typical_case_pad_modulus': {r['installed_gravity']: r['rows_in_window'] for r in typical},
        'largest_gap_reduction_from_case_pad_alone_mm': {
            'typical_case_pad_modulus_nominal_plate': r6(next(
                l['total_force_N'] for l in case_levels if l['case_pad_modulus_factor'] == 1.0) * plates[1.0]['q'].max()),
            'typical_case_pad_modulus': r6(drop(typical, 'gap_change_from_case_pad_alone_mm')),
            'swept': r6(drop(loaded_levels, 'gap_change_from_case_pad_alone_mm')),
            'note': 'The first figure is the free plate deflection at the patch (no inner pad reaction); the others are solved rows.'},
        'largest_gap_reduction_from_measured_mm': {
            'typical_case_pad_modulus': {r['installed_gravity']: r6(drop([r], 'gap_change_from_measured_mm')) for r in typical},
            'swept': r6(drop(loaded_levels, 'gap_change_from_measured_mm')),
            'note': 'Includes the board weight reversing when the plate is down; the measurement is made component face down.'},
        'measured_gap_needed_to_stay_in_window_mm': {
            'typical_case_pad_modulus': {r['installed_gravity']: needed([r]) for r in typical},
            'swept': needed(loaded_levels),
            'note': 'A gap measured at W1 / W3 before the case pad is fitted must be at least the first figure for the '
                    'installed gap to stay at or above the window minimum. A first figure above the second means no measured gap in the window suffices.'},
        'inner_pad_total_force_limit_N': force_limit,
        'maximum_inner_pad_total_force_N': inner_force_max,
        'inner_pad_force_within_limit': inner_force_max <= force_limit,
        'plate_to_board_clearance_criterion_mm': criterion,
        'minimum_plate_to_board_separation_mm': min_sep,
        'plate_to_board_separation_margin_mm': r6(min_sep - criterion),
        'plate_stays_clear_of_the_board': min_sep >= criterion,
        'flatness_allowance_not_included_mm': r6(flat),
        'plate_to_board_separation_margin_less_flatness_allowance_mm': r6(min_sep - flat - criterion),
    }
    floating = {
        'question': 'Does a flat enclosure wall stay clear of the corner washers and screw heads, which touch the plate?',
        'head_above_plate_outer_face_mm': {'nominal': r6(head), 'with_washer_tolerance': r6(head_max)},
        'case_pad_compressed_mm': r6(compressed),
        'wall_to_head_clearance_mm': {'nominal': r6(compressed - head), 'with_washer_tolerance': r6(compressed - head_max)},
        'criterion_mm': criterion,
        'margin_over_criterion_mm': {'nominal': r6(compressed - head - criterion), 'with_washer_tolerance': r6(compressed - head_max - criterion)},
        'holds_at_assumed_compression': compressed - head_max >= criterion,
        'compression_at_which_criterion_is_reached': {'nominal': r6(1 - (head + criterion) / CASE_PAD_FREE_THICKNESS_MM),
                                                      'with_washer_tolerance': r6(1 - (head_max + criterion) / CASE_PAD_FREE_THICKNESS_MM)},
        'compression_at_which_a_head_touches_the_wall': r6(1 - head / CASE_PAD_FREE_THICKNESS_MM),
        'plate_deflection_effect': 'None at the heads: they stand on the corner stops, where the plate does not deflect. '
                                   'Between the corners the plate moves away from the wall, which lowers the local pad compression.',
        'not_included': ['enclosure wall flatness and its deflection under the pad reaction', 'screw head height tolerance (not in the contract)',
                         'pad thickness tolerance, creep and relaxation', 'items standing in the plate reliefs'],
    }
    open_items = []
    if not window_holds:
        open_items.append({
            'id': 'PD20-CASE-PAD-GAP', 'status': 'OPEN owner decision',
            'detail': f"The case-pad load alone is calculated to reduce the inner gap by up to {drop(typical, 'gap_change_from_case_pad_alone_mm'):.3f} mm at the "
                      f"typical pad modulus and {drop(loaded_levels, 'gap_change_from_case_pad_alone_mm'):.3f} mm across the sweep, against a "
                      f"{hi_w - lo_w:.2f} mm window; with the board weight reversed (plate down) up to {drop(loaded_levels, 'gap_change_from_measured_mm'):.3f} mm. "
                      "The stop set only goes thinner than 1.20 mm and the witness holes are covered once the pad is on, so the A1 "
                      "procedure can neither correct nor observe it."})
    if not checks['plate_stays_clear_of_the_board']:
        open_items.append({'id': 'PD20-CASE-PAD-CLEARANCE', 'status': 'OPEN owner decision',
                           'detail': f"Calculated minimum plate-to-board separation {min_sep:.3f} mm is below the {criterion:.2f} mm criterion."})
    return {
        'schema_version': 1, 'revision': contract.revision, 'mode': 'case-coupled (OPTION, NOT RUN)',
        'status': 'CALCULATED SENSITIVITY, NOT MEASUREMENT',
        'label': 'CALCULATED SENSITIVITY, NOT MEASUREMENT',
        'scope': 'Adds one load case to the PD20-Cooler-A1 compression screen: a pad between the plate outer face and an '
                 'enclosure wall. No A1 file, contract value or drawing is changed, and nothing here adopts the mode.',
        'inputs_sha256': {key: sha256(ROOT / path) for key, path in INPUTS.items()},
        'input_paths': INPUTS,
        'method': 'Two Kirchhoff plates (the A1 Rayleigh-Ritz solver, unchanged) on the same four point supports H4-H7: the B20 as in '
                  'the A1 screen and the aluminium plate as a solid rectangle. The two inner patches are linear springs between them. '
                  'The case pad is a uniform pressure on the plate, total force = modulus x strain x plate net area. For each '
                  'combination the stop is first selected as the contract prescribes (thickest first, measured with the component '
                  'face down and no case pad); the case-pad load and the installed gravity direction are then applied to that selection.',
        'assumptions': {
            'case_pad': {'free_thickness_mm': CASE_PAD_FREE_THICKNESS_MM, 'compression': strain, 'compressed_thickness_mm': r6(compressed),
                         'modulus_kPa': p['typical_youngs_modulus_kPa'], 'modulus_factors': list(CASE_PAD_MODULUS_FACTORS),
                         'coverage': 'whole plate net area (largest load)', 'loaded_area_mm2': r6(net_area),
                         'basis': 'ASSUMED. No pad part is chosen; the modulus is the inner pad TDS typical value. Thickness and '
                                  'compression are the working figures in boards/board-b20-draft/mount-envelope.json.'},
            'plate': {'E_GPa': PLATE_E_GPA, 'poisson_ratio': PLATE_POISSON, 'thickness_mm': contract.plate['thickness'],
                      'stiffness_factors': list(PLATE_STIFFNESS_FACTORS),
                      'basis': 'ASSUMED 6061-T6 handbook constants; 0.75 allows for 2.9 mm minimum thickness and the through reliefs, '
                               'which the solid-rectangle model omits.'},
            'supports': 'Point supports at H4-H7 for both plates (the clamped stop seats give no credited rotational restraint).',
            'board': 'FR-4 modulus, board weight, inner pad modulus and thickness, stop tolerance and the Board P-stiffened P3 case as in the A1 contract.',
            'installed_gravity': list(INSTALLED_GRAVITY),
            'flatness': 'Not added: board and plate flatness are what the W1 / W3 measurement captures before the case pad is fitted.',
        },
        'case_pad_load': {'net_plate_area_mm2': r6(net_area),
                          'levels': [{k: r6(v) for k, v in lvl.items()} for lvl in case_levels],
                          'plate_deflection_per_newton_mm': {
                              str(pf): {'centre': r6(pl['q_centre']), **{i: r6(v) for i, v in zip(ids, pl['q'])}} for pf, pl in plates.items()},
                          'corner_reaction_mean_N': [r6(l['total_force_N'] / 4) for l in case_levels],
                          'stop_bearing_area_mm2': r6(stop_area),
                          'stop_bearing_stress_MPa_at_largest_load': r6(max_force / 4 / stop_area),
                          'load_path': 'Plate -> four PEEK stops -> B20 at H4-H7 -> printed standoffs in compression -> host board. '
                                       'The load adds to the stop clamp; it does not load the screw threads.'},
        'checks': checks,
        'results': results,
        'floating_condition': floating,
        'open_items': open_items,
        'limits': ['Pressure is held constant. A real pad sheds load where the plate moves away from the wall, so the calculated reduction is an upper estimate for a given modulus; gap pads also stiffen with strain and relax with time.',
                   'The plate is a solid rectangle on point supports; reliefs, witness holes and the clamped seats are not modelled. The 0.75 stiffness factor is an allowance, not a calculation.',
                   'Partial pad coverage scales the load: use plate_deflection_per_newton_mm with the actual force. A pad clear of the plate centre loads the gap less than the same force spread uniformly; this is not evaluated.',
                   'Enclosure wall stiffness, flatness and the host depth tolerance set the real compression; none is on record.',
                   'Printed standoff creep under the sustained load, thermal expansion and the thermal effect of a changed inner gap are not evaluated.',
                   'Combinations with no suitable stop before the load is applied belong to the open A1 item PD20-COOLER-GAP-SPREAD and are excluded from the loaded rows.'],
        'cases': cases,
    }


def dumps(doc):
    return json.dumps(doc, indent=1, ensure_ascii=False) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    text = dumps(build(Contract()))
    if args.check:
        if not args.out.is_file() or args.out.read_text() != text:
            print(f'FAIL: {args.out} is missing or differs from the recomputed load case', file=sys.stderr)
            return 1
        print(f'PASS: {args.out.relative_to(ROOT)} reproduces byte-for-byte (CALCULATED SENSITIVITY, NOT MEASUREMENT)')
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
    print(f'Wrote {args.out.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
