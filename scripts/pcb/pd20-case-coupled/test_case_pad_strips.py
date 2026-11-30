#!/usr/bin/env python3
"""Freshness and consistency gate for the PD20 two-strip case-pad load case (stdlib only; no recalculation).

    python3 -m unittest discover -s scripts/pcb/pd20-case-coupled -p 'test_*.py'

It proves that the committed record still binds its inputs by SHA-256 and that its summary follows from its own rows.
The calculation itself is replayed by `uv run case_pad_strips.py --check`. Neither is a measurement or an acceptance
of the case-coupled mode.
"""
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
RECORD = ROOT / 'manufacturing/pd20-case-coupled/case-pad-strips-load-case.json'


class CasePadStripsLoadCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(RECORD.read_text())
        cls.contract = json.loads((ROOT / cls.doc['input_paths']['cooler_contract']).read_text())

    def test_inputs_are_bound(self):
        self.assertIn('this_program', self.doc['input_paths'])
        for key, path in self.doc['input_paths'].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), self.doc['inputs_sha256'][key], path)

    def test_it_is_labelled_as_a_calculation(self):
        self.assertEqual(self.doc['status'], 'CALCULATED SENSITIVITY, NOT MEASUREMENT')
        self.assertEqual(self.doc['revision'], self.contract['revision'])
        self.assertIn('NOT RUN', self.doc['mode'])
        self.assertIn('case-coupled only', self.doc['mode'])

    def test_strips_and_forces_follow_from_the_assumptions(self):
        a, checks = self.doc['assumptions'], self.doc['checks']
        areas = {k: (b[2] - b[0]) * (b[3] - b[1]) for k, b in a['strips_b20_mm'].items()}
        self.assertEqual(areas, a['strip_area_mm2'])
        self.assertEqual(checks['strip_area_mm2'], sum(areas.values()))
        self.assertEqual(checks['strip_area_within_limit'], sum(areas.values()) <= checks['strip_area_limit_mm2'])
        self.assertEqual((min(a['compressions']), max(a['compressions'])), (0.10, 0.20))
        self.assertEqual(a['modulus_kPa'], self.contract['pad']['typical_youngs_modulus_kPa'])
        for factor in a['modulus_factors']:
            for compression in a['compressions']:
                key = f'{factor}x_at_{round(compression * 100)}_percent'
                self.assertAlmostEqual(self.doc['case_pad_force_N'][key],
                                       a['modulus_kPa'] * 1e-3 * factor * compression * sum(areas.values()), places=6)

    def test_summary_follows_from_the_rows(self):
        lo = self.contract['pad']['installed_gap_min']
        checks, cases = self.doc['checks'], self.doc['cases']
        self.assertEqual(checks['gap_window_mm'][0], lo)
        for name, rule in self.doc['selection_rules'].items():
            rows = [c['rules'][name] for c in cases if c['rules'][name]['selected_stop_mm'] is not None]
            margins = [r['margin_to_window_minimum_at_2x_mm'] for r in rows]
            self.assertEqual(rule['combinations'], len(cases))
            self.assertEqual(rule['with_a_stop'], len(rows))
            self.assertEqual(rule['failing_at_2x'], sum(m < 0 for m in margins))
            self.assertAlmostEqual(rule['worst_margin_to_window_minimum_at_2x_mm'], min(margins), places=6)
            self.assertEqual(rule['passes_at_2x_for_every_combination_with_a_stop'], min(margins) >= 0)
            for r in rows:
                self.assertAlmostEqual(r['margin_to_window_minimum_at_2x_mm'],
                                       min(r['gap_at_2x_modulus_and_20_percent_mm'].values()) - lo, places=6)
        a1, headroom = self.doc['selection_rules']['a1_rule'], self.doc['selection_rules']['headroom_rule']
        self.assertEqual(checks['a1_selection_passes_at_2x'], a1['passes_at_2x_for_every_combination_with_a_stop'])
        self.assertEqual(checks['a1_selection_failing_combinations'], [a1['failing_at_2x'], a1['with_a_stop']])
        self.assertEqual(checks['headroom_selection_passes_at_2x'], headroom['passes_at_2x_for_every_combination_with_a_stop'])
        best = self.doc['selection_rules'][f"headroom_rule_with_{checks['best_single_intermediate_stop_mm']}"]
        self.assertEqual(checks['combinations_gained_by_it'], best['with_a_stop'] - headroom['with_a_stop'])

    def test_reduction_limits(self):
        checks = self.doc['checks']
        reduction, limits = checks['gap_reduction_mm'], checks['gap_reduction_limits_mm']
        self.assertEqual(checks['gap_reduction_within_limits'],
                         reduction['typical_modulus_20_percent'] <= limits['typical_modulus']
                         and reduction['twice_modulus_20_percent'] <= limits['twice_modulus'])
        self.assertEqual(checks['plate_stays_clear_of_the_board'],
                         checks['minimum_plate_to_board_separation_mm'] >= checks['plate_to_board_clearance_criterion_mm'])
        self.assertEqual(checks['inner_pad_force_within_limit'],
                         checks['maximum_inner_pad_total_force_N'] <= checks['inner_pad_total_force_limit_N'])

    def test_the_pass_criterion_is_the_recorded_acceptance_floor(self):
        checks = self.doc['checks']
        envelope = json.loads((ROOT / 'boards/board-b20-draft/mount-envelope.json').read_text())
        rule = envelope['case_coupled_mode']['inner_gap_acceptance']
        self.assertEqual((checks['acceptance_floor_mm'], checks['acceptance_maximum_mm']),
                         (rule['measured_gap_floor_mm'], rule['measured_gap_maximum_mm']))
        self.assertEqual(checks['acceptance_maximum_mm'], self.contract['pad']['installed_gap_max'])
        kit = self.doc['selection_rules'][f"headroom_rule_with_{checks['kit_stop_mm']}"]
        self.assertEqual(kit['stop_set_mm'], rule['kit_stop_set_mm'])
        self.assertEqual(kit['accepted_measured_gap_mm'], [checks['acceptance_floor_mm'], checks['acceptance_maximum_mm']])
        self.assertEqual(checks['accepted_with_the_kit_stop_set'], [kit['with_a_stop'], kit['combinations']])
        self.assertEqual(checks['failing_at_2x_among_the_accepted'], kit['failing_at_2x'])
        self.assertEqual(checks['passes'], checks['acceptance_floor_is_the_swept_rule'] and kit['failing_at_2x'] == 0 and kit['with_a_stop'] > 0)
        # the standalone window and stop set are not changed by the case-coupled rule
        self.assertNotIn(checks['kit_stop_mm'], self.contract['mount']['custom_stop']['selectable_heights'])
        self.assertIn('stays a standalone PD20', ' '.join(rule['failure_path']))
        self.assertIn('No shimming', rule['not_allowed'])

    def test_the_kit_stop_record_is_bound(self):
        kit_dir = ROOT / 'manufacturing/pd20-case-coupled/kit'
        kit = json.loads((kit_dir / 'kit.json').read_text())
        for key, path in kit['input_paths'].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), kit['inputs_sha256'][key], path)
        for name, digest in kit['outputs_sha256'].items():
            self.assertEqual(hashlib.sha256((kit_dir / name).read_bytes()).hexdigest(), digest, name)
        stop = self.contract['mount']['custom_stop']
        self.assertEqual((kit['od_mm'], kit['bore_mm'], kit['material']), (stop['od'], stop['bore'], stop['material']))
        self.assertEqual(kit['height_mm'], self.doc['checks']['kit_stop_mm'])
        self.assertEqual(kit['cad_check']['bounding_box_mm'], [stop['od'], stop['od'], kit['height_mm']])
        self.assertTrue(kit['status'].startswith('CAD ONLY'))

    def test_the_open_item_stays_open(self):
        self.assertEqual(self.doc['open_items'][0]['id'], 'PD20-CASE-PAD-GAP')
        self.assertTrue(self.doc['open_items'][0]['status'].startswith('OPEN'))


if __name__ == '__main__':
    unittest.main()
