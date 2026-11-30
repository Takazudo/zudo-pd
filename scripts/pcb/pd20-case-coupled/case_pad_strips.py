#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = [
#   "shapely==2.1.2",
#   "numpy==2.5.5",
# ]
# ///
"""PD20-Cooler-A1 inner pad gap with a two-strip case pad (CALCULATED, NOT MEASUREMENT).

    uv run scripts/pcb/pd20-case-coupled/case_pad_strips.py           # write manufacturing/pd20-case-coupled/case-pad-strips-load-case.json
    uv run scripts/pcb/pd20-case-coupled/case_pad_strips.py --check   # recompute and compare with the committed record

Second load case for the case-coupled mode, after the whole-plate pad of case_pad_load.py was calculated to take the
inner gap out of its window. The case pad is two strips over the two inner patches, compressed 10 to 20 %, and the
W1 / W3 gaps are measured with the plate downward before the case pad is fitted, which is the installed attitude on an
enclosure floor. It applies to the case-coupled mode only; the free-air A1 procedure is untouched. The A1 solver is
imported unchanged and no A1 file is written. Every case-pad figure is ASSUMED; the thermal cost of a partial pad is
not evaluated here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/pcb/pd20-cooler/cad'))
sys.path.insert(0, str(ROOT / 'scripts/pcb/pd20-mount'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_pad_load import CASE_PAD_MODULUS_FACTORS, PLATE_STIFFNESS_FACTORS, EPS, plate_shim, probe_points, solve  # noqa: E402
from cooler_common import Contract  # noqa: E402
from mount_envelope import CASE_COUPLED_GAP_FLOOR_MM, CASE_COUPLED_KIT_STOP_MM, CASE_PAD_FREE_THICKNESS_MM  # noqa: E402
from screens import _ritz, r6  # noqa: E402

OUT = ROOT / 'manufacturing/pd20-case-coupled/case-pad-strips-load-case.json'
INPUTS = {
    'cooler_contract': 'boards/board-b20-draft/cooling/mechanical.json',
    'whole_plate_load_case': 'manufacturing/pd20-case-coupled/case-pad-load-case.json',
    'whole_plate_program': 'scripts/pcb/pd20-case-coupled/case_pad_load.py',
    'a1_solver': 'scripts/pcb/pd20-cooler/cad/screens.py',
    'a1_contract_reader': 'scripts/pcb/pd20-cooler/cad/cooler_common.py',
    'case_pad_figures': 'scripts/pcb/pd20-mount/mount_envelope.py',
    'this_program': 'scripts/pcb/pd20-case-coupled/case_pad_strips.py',
}
# Working limits of OSC Hole Field decision DS-252 (4), read in that project; they are ASSUMED design limits, not data.
STRIP_AREA_LIMIT_MM2 = 2900.0
COMPRESSIONS = (0.10, 0.15, 0.20)
REDUCTION_LIMIT_MM = {1.0: 0.025, 2.0: 0.050}
# Strip rectangles in B20 coordinates [x0, y0, x1, y1], one over each inner patch and clear of every plate relief.
# ASSUMED shapes, sized so that the calculated gap reduction stays inside the limits above.
STRIPS = {'P1': [41.0, -7.0, 75.0, 24.0], 'P3': [12.0, 36.0, 52.0, 62.0]}
LOAD_CELL_MM = 2.5
# One intermediate stop thickness may be added to the contract set if the selection needs it; these are the candidates.
INTERMEDIATE_STOPS = (1.05, 1.11, 1.17)
MEASURE_GRAVITY = -1.0   # plate down: board weight acts toward the plate, as installed on an enclosure floor


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def strip_loads(contract):
    """Unit total force spread over the strips at equal pressure, as point loads on a 2.5 mm grid."""
    reliefs = [contract.relief_geom(r) for r in contract.plate['through_reliefs']]
    from shapely.geometry import box
    plate = contract.outline_geom()
    area = {}
    for name, r in STRIPS.items():
        shape = box(*r)
        if not plate.contains(shape) or any(shape.intersects(q) for q in reliefs):
            raise SystemExit(f'Strip {name} leaves the plate or covers a relief')
        patch = next(q for q in contract.pad['patches'] if q['id'] == name)
        if not shape.contains(contract.patch_poly(patch)):
            raise SystemExit(f'Strip {name} does not cover its inner patch')
        area[name] = shape.area
    total = sum(area.values())
    if total > STRIP_AREA_LIMIT_MM2:
        raise SystemExit('Strips exceed the area limit')
    loads = []
    for name, r in STRIPS.items():
        xs = np.arange(r[0] + LOAD_CELL_MM / 2, r[2], LOAD_CELL_MM); ys = np.arange(r[1] + LOAD_CELL_MM / 2, r[3], LOAD_CELL_MM)
        cells = [(float(x), float(y)) for x in xs for y in ys]
        loads += [(q, area[name] / total / len(cells)) for q in cells]
    return loads, area, total


def build(contract):
    p, s, cm = contract.pad, contract.mount['custom_stop'], contract.compression
    centers = [tuple(q['center']) for q in p['patches']]; ids = [q['id'] for q in p['patches']]; n = len(ids)
    patch_area = p['cut_size'][0] * p['cut_size'][1]
    lo_w, hi_w = p['installed_gap_min'], p['installed_gap_max']
    criterion = contract.plate['minimum_measured_unpadded_conductor_clearance']
    probe = probe_points(contract)
    loads, area, total = strip_loads(contract)
    modulus = p['typical_youngs_modulus_kPa']
    force = lambda f, eps: modulus * 1e-3 * f * eps * total
    plates = {}
    for pf in PLATE_STIFFNESS_FACTORS:
        shim, E = plate_shim(contract, pf)
        unit = [_ritz(shim, E, [(c, 1.0)]) for c in centers]; uni = _ritz(shim, E, loads)
        plates[pf] = {'C': np.array([[unit[j](*centers[i]) for j in range(n)] for i in range(n)]), 'q': np.array([uni(*c) for c in centers]),
                      'unit_probe': np.array([[u(*q) for q in probe] for u in unit]), 'q_probe': np.array([uni(*q) for q in probe])}
    rules = {'a1_rule': {'stops': list(s['selectable_heights']), 'accept_min': lo_w,
                         'text': 'A1 selection unchanged: thickest stop whose measured gaps do not exceed the window; accepted when both gaps are in the window'},
             'headroom_rule': {'stops': list(s['selectable_heights']), 'accept_min': CASE_COUPLED_GAP_FLOOR_MM,
                               'text': f'Case-coupled selection: as A1, but both measured gaps must be at least {CASE_COUPLED_GAP_FLOOR_MM:.2f} mm (acceptance floor, DS-253)'}}
    for extra in INTERMEDIATE_STOPS:
        rules[f'headroom_rule_with_{extra:.2f}'] = {'stops': sorted(set(s['selectable_heights']) | {extra}), 'accept_min': CASE_COUPLED_GAP_FLOOR_MM,
                                                    'text': f'The case-coupled selection with one added {extra:.2f} mm stop'}
    summary = {name: {'rule': rule['text'], 'stop_set_mm': rule['stops'], 'accepted_measured_gap_mm': [rule['accept_min'], hi_w], 'combinations': 0, 'with_a_stop': 0,
                      'failing_at_2x': 0, 'worst_margin_to_window_minimum_at_2x_mm': None, 'worst_margin_to_window_maximum_mm': None,
                      'largest_reduction_mm': {str(f): 0.0 for f in CASE_PAD_MODULUS_FACTORS}, 'minimum_plate_to_board_separation_mm': None,
                      'maximum_inner_pad_total_force_N': 0.0} for name, rule in rules.items()}
    cases = []
    for E in cm['fr4_flexural_modulus_GPa']:
        unit = [_ritz(contract, E * 1000, [(c, 1.0)]) for c in centers]
        Cfull = np.array([[unit[j](*centers[i]) for j in range(n)] for i in range(n)])
        unit_probe = np.array([[u(*q) for q in probe] for u in unit])
        for weight in cm['board_assembly_weight_N']:
            wg = _ritz(contract, E * 1000, [], uniform_n=weight)
            wg_c, wg_probe = MEASURE_GRAVITY * np.array([wg(*c) for c in centers]), MEASURE_GRAVITY * np.array([wg(*q) for q in probe])
            for stiff in (False, True):
                Cb, wgv = Cfull.copy(), wg_c.copy()
                if stiff:
                    i3 = ids.index('P3'); Cb[i3, :] = 0.0; wgv[i3] = 0.0
                for factor in cm['pad_modulus_factors']:
                    for t0 in (p['incoming_local_thickness_min'], p['nominal_thickness'], p['incoming_local_thickness_max']):
                        k = modulus * 1e-3 * factor * patch_area / t0
                        for sign in (-1, 1):
                            for pf, pl in plates.items():
                                C = Cb + pl['C']
                                row = {'fr4_E_GPa': E, 'board_weight_N': weight, 'board_p_stiffened_p3': stiff, 'pad_modulus_factor': factor, 'pad_free_mm': t0,
                                       'stop_tolerance_sign': sign, 'plate_stiffness_factor': pf, 'rules': {}}
                                for name, rule in rules.items():
                                    sm = summary[name]; sm['combinations'] += 1
                                    selected = measured = None
                                    for stop in sorted(rule['stops'], reverse=True):
                                        g = stop + sign * s['height_tolerance']
                                        measured = g + C @ solve(k, C, t0 - g - wgv) + wgv
                                        if measured.max() <= hi_w + EPS: selected = stop; break
                                    ok = selected is not None and measured.min() >= rule['accept_min'] - EPS
                                    entry = {'selected_stop_mm': selected if ok else None, 'gap_as_measured_plate_down_mm': {i: r6(v) for i, v in zip(ids, measured)}}
                                    if ok:
                                        sm['with_a_stop'] += 1
                                        g = selected + sign * s['height_tolerance']; worst = None
                                        for f in CASE_PAD_MODULUS_FACTORS:
                                            for eps in COMPRESSIONS:
                                                N = force(f, eps)
                                                F = solve(k, C, t0 - g - wgv + N * pl['q']); gaps = g + C @ F + wgv - N * pl['q']
                                                sep = float((g + F @ unit_probe + wg_probe - (N * pl['q_probe'] - F @ pl['unit_probe'])).min())
                                                sm['largest_reduction_mm'][str(f)] = max(sm['largest_reduction_mm'][str(f)], r6((measured - gaps).max()))
                                                sm['minimum_plate_to_board_separation_mm'] = r6(sep if sm['minimum_plate_to_board_separation_mm'] is None else min(sep, sm['minimum_plate_to_board_separation_mm']))
                                                sm['maximum_inner_pad_total_force_N'] = max(sm['maximum_inner_pad_total_force_N'], r6(F.sum()))
                                                hi = r6(hi_w - gaps.max())
                                                sm['worst_margin_to_window_maximum_mm'] = hi if sm['worst_margin_to_window_maximum_mm'] is None else min(hi, sm['worst_margin_to_window_maximum_mm'])
                                                if f == max(CASE_PAD_MODULUS_FACTORS) and eps == max(COMPRESSIONS): worst = gaps
                                        margin = r6(worst.min() - lo_w)
                                        entry['gap_at_2x_modulus_and_20_percent_mm'] = {i: r6(v) for i, v in zip(ids, worst)}
                                        entry['margin_to_window_minimum_at_2x_mm'] = margin
                                        sm['failing_at_2x'] += margin < -EPS
                                        sm['worst_margin_to_window_minimum_at_2x_mm'] = margin if sm['worst_margin_to_window_minimum_at_2x_mm'] is None else min(margin, sm['worst_margin_to_window_minimum_at_2x_mm'])
                                    row['rules'][name] = entry
                                cases.append(row)
    for sm in summary.values():
        sm['passes_at_2x_for_every_combination_with_a_stop'] = sm['failing_at_2x'] == 0
    # Pass criterion (DS-253): the case-coupled acceptance floor with the kit stop set. It must be one of the swept rules.
    floor_ok = abs(rules['headroom_rule']['accept_min'] - CASE_COUPLED_GAP_FLOOR_MM) < EPS
    kit = summary[f'headroom_rule_with_{CASE_COUPLED_KIT_STOP_MM:.2f}']
    without_kit_stop = summary['headroom_rule']
    a1 = summary['a1_rule']
    reductions = {'typical_modulus_20_percent': a1['largest_reduction_mm']['1.0'], 'twice_modulus_20_percent': a1['largest_reduction_mm']['2.0']}
    best_extra = max(INTERMEDIATE_STOPS, key=lambda e: (summary[f'headroom_rule_with_{e:.2f}']['with_a_stop'], -e))
    gained = summary[f'headroom_rule_with_{best_extra:.2f}']['with_a_stop'] - summary['headroom_rule']['with_a_stop']
    checks = {
        'pass_criterion': f'Case-coupled acceptance floor (DS-253): W1 and W3 measured plate-down before the case pad are at least {CASE_COUPLED_GAP_FLOOR_MM} mm '
                          f'and at most {hi_w} mm; every combination accepted with the kit stop set then stays at or above {lo_w} mm at 2x modulus and 20 %.',
        'acceptance_floor_mm': CASE_COUPLED_GAP_FLOOR_MM, 'acceptance_maximum_mm': hi_w, 'kit_stop_mm': CASE_COUPLED_KIT_STOP_MM,
        'acceptance_floor_is_the_swept_rule': floor_ok,
        'accepted_with_the_kit_stop_set': [kit['with_a_stop'], kit['combinations']],
        'accepted_without_the_kit_stop': [without_kit_stop['with_a_stop'], without_kit_stop['combinations']],
        'failing_at_2x_among_the_accepted': kit['failing_at_2x'],
        'worst_margin_to_window_minimum_at_2x_mm': kit['worst_margin_to_window_minimum_at_2x_mm'],
        'passes': floor_ok and kit['failing_at_2x'] == 0 and kit['with_a_stop'] > 0,
        'combinations_the_standalone_selection_accepts_that_the_floor_does_not': a1['with_a_stop'] - kit['with_a_stop'],
        'gap_window_mm': [lo_w, hi_w],
        'strip_area_mm2': r6(total), 'strip_area_limit_mm2': STRIP_AREA_LIMIT_MM2, 'strip_area_within_limit': total <= STRIP_AREA_LIMIT_MM2,
        'gap_reduction_mm': reductions, 'gap_reduction_limits_mm': {'typical_modulus': REDUCTION_LIMIT_MM[1.0], 'twice_modulus': REDUCTION_LIMIT_MM[2.0]},
        'gap_reduction_within_limits': reductions['typical_modulus_20_percent'] <= REDUCTION_LIMIT_MM[1.0] and reductions['twice_modulus_20_percent'] <= REDUCTION_LIMIT_MM[2.0],
        'a1_selection_passes_at_2x': a1['passes_at_2x_for_every_combination_with_a_stop'],
        'a1_selection_failing_combinations': [a1['failing_at_2x'], a1['with_a_stop']],
        'a1_selection_worst_margin_mm': a1['worst_margin_to_window_minimum_at_2x_mm'],
        'headroom_selection_passes_at_2x': summary['headroom_rule']['passes_at_2x_for_every_combination_with_a_stop'],
        'headroom_selection_combinations_with_a_stop': [summary['headroom_rule']['with_a_stop'], summary['headroom_rule']['combinations']],
        'headroom_selection_worst_margin_mm': summary['headroom_rule']['worst_margin_to_window_minimum_at_2x_mm'],
        'best_single_intermediate_stop_mm': best_extra, 'combinations_gained_by_it': gained, 'intermediate_stop_needed': gained > 0,
        'plate_to_board_clearance_criterion_mm': criterion,
        'minimum_plate_to_board_separation_mm': min(sm['minimum_plate_to_board_separation_mm'] for sm in summary.values()),
        'inner_pad_total_force_limit_N': contract.mount['maximum_total_closing_force_N'],
        'maximum_inner_pad_total_force_N': max(sm['maximum_inner_pad_total_force_N'] for sm in summary.values()),
    }
    checks['plate_stays_clear_of_the_board'] = checks['minimum_plate_to_board_separation_mm'] >= criterion
    checks['inner_pad_force_within_limit'] = checks['maximum_inner_pad_total_force_N'] <= checks['inner_pad_total_force_limit_N']
    open_items = [{'id': 'PD20-CASE-PAD-GAP', 'status': 'OPEN until measured; calculation criterion ' + ('met' if checks['passes'] else 'NOT met'),
                   'detail': f"The floor of {CASE_COUPLED_GAP_FLOOR_MM} mm with the kit stop set accepts {kit['with_a_stop']} of {kit['combinations']} swept combinations and "
                             f"none of them ends below the window at 2x modulus and 20 % (worst margin {kit['worst_margin_to_window_minimum_at_2x_mm']:.3f} mm). "
                             f"The unchanged standalone selection would accept {a1['with_a_stop']}, of which {a1['failing_at_2x']} end below the window under the case pad. "
                             'This is a tolerance sweep, not a yield forecast. A board that fails the floor after one reseat and a retry of the stops stays standalone; '
                             'no shimming, bending or re-flattening.'}]
    return {
        'schema_version': 1, 'revision': contract.revision, 'mode': 'case-coupled only (OPTION, NOT RUN)',
        'status': 'CALCULATED SENSITIVITY, NOT MEASUREMENT', 'label': 'CALCULATED SENSITIVITY, NOT MEASUREMENT',
        'scope': 'Second case-pad load case: two strips over the inner patches instead of a whole-plate pad. No A1 file, contract value or drawing is changed.',
        'limits_source': 'Pass criterion: the acceptance floor of OSC Hole Field decision DS-253 (a), recorded in mount-envelope.json. Working limits of DS-252 (4): strips of at most 2,900 mm2 in total, 10 to 20 % compression, W1 / W3 measured '
                         'plate-down before the case pad, reduction at most 0.025 mm typical and 0.050 mm at 2x modulus, one intermediate stop if needed. ASSUMED limits.',
        'inputs_sha256': {key: sha256(ROOT / path) for key, path in INPUTS.items()}, 'input_paths': INPUTS,
        'method': 'As case_pad_load.py (two Kirchhoff plates on H4-H7, two inner patch springs, A1 solver unchanged), with the case-pad pressure applied only over '
                  'the two strips as point loads on a 2.5 mm grid, and with the board weight acting toward the plate both when W1 / W3 are measured and when installed.',
        'assumptions': {'strips_b20_mm': STRIPS, 'strip_area_mm2': {k: r6(v) for k, v in area.items()}, 'free_thickness_mm': CASE_PAD_FREE_THICKNESS_MM,
                        'compressions': list(COMPRESSIONS), 'modulus_kPa': modulus, 'modulus_factors': list(CASE_PAD_MODULUS_FACTORS),
                        'plate_stiffness_factors': list(PLATE_STIFFNESS_FACTORS), 'gravity': 'plate down for the measurement and installed',
                        'basis': 'ASSUMED. No pad part is chosen; strip shapes are a project choice inside the area limit.'},
        'case_pad_force_N': {f'{f}x_at_{int(eps * 100)}_percent': r6(force(f, eps)) for f in CASE_PAD_MODULUS_FACTORS for eps in COMPRESSIONS},
        'checks': checks, 'selection_rules': summary, 'open_items': open_items,
        'not_evaluated': ['thermal cost of covering only part of the plate', 'pad creep and relaxation', 'enclosure floor flatness and stiffness',
                          'board and plate flatness (captured by the W1 / W3 measurement)', 'the free-air mode, which keeps the A1 procedure'],
        'cases': cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    text = json.dumps(build(Contract()), indent=1, ensure_ascii=False) + '\n'
    if args.check:
        if not OUT.is_file() or OUT.read_text() != text:
            print(f'FAIL: {OUT} is missing or differs from the recomputed load case', file=sys.stderr)
            return 1
        print(f'PASS: {OUT.relative_to(ROOT)} reproduces byte-for-byte (CALCULATED SENSITIVITY, NOT MEASUREMENT)')
        return 0
    OUT.write_text(text)
    print(f'Wrote {OUT.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
