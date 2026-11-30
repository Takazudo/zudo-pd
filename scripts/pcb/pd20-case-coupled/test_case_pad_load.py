#!/usr/bin/env python3
"""Freshness and consistency gate for the PD20 case-pad load case (stdlib only; no numpy, no recalculation).

    python3 -m unittest discover -s scripts/pcb/pd20-case-coupled -p 'test_*.py'

It proves that the committed record still binds its inputs by SHA-256 and that its summary follows from its own rows
and from the cooler contract. The calculation itself is replayed by `uv run case_pad_load.py --check`. Neither is a
measurement or an acceptance of the case-coupled mode.
"""
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
RECORD = ROOT / 'manufacturing/pd20-case-coupled/case-pad-load-case.json'


class CasePadLoadCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(RECORD.read_text())
        cls.contract = json.loads((ROOT / cls.doc['input_paths']['cooler_contract']).read_text())
        cls.envelope = json.loads((ROOT / cls.doc['input_paths']['mount_envelope_record']).read_text())

    def test_inputs_are_bound(self):
        self.assertIn('this_program', self.doc['input_paths'])
        for key, path in self.doc['input_paths'].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), self.doc['inputs_sha256'][key], path)

    def test_it_is_labelled_as_a_calculation(self):
        self.assertEqual(self.doc['status'], 'CALCULATED SENSITIVITY, NOT MEASUREMENT')
        self.assertEqual(self.doc['revision'], self.contract['revision'])
        self.assertIn('NOT RUN', self.doc['mode'])
        self.assertTrue(self.doc['checks']['rigid_unloaded_rows_reproduce_a1_screen'])

    def test_case_pad_figures_are_the_mount_envelope_figures(self):
        pad, assumed = self.doc['assumptions']['case_pad'], self.envelope['case_coupled_mode']['case_pad_assumed']
        self.assertEqual((pad['free_thickness_mm'], pad['compression'], pad['compressed_thickness_mm']),
                         (assumed['free_thickness_mm'], assumed['compression'], assumed['compressed_thickness_mm']))
        self.assertEqual(pad['modulus_kPa'], self.contract['pad']['typical_youngs_modulus_kPa'])
        for level in self.doc['case_pad_load']['levels']:
            expected = pad['modulus_kPa'] * 1e-3 * level['case_pad_modulus_factor'] * pad['compression'] * pad['loaded_area_mm2']
            self.assertAlmostEqual(level['total_force_N'], expected, places=4)

    def test_summary_follows_from_the_rows(self):
        lo, hi = self.contract['pad']['installed_gap_min'], self.contract['pad']['installed_gap_max']
        checks = self.doc['checks']
        self.assertEqual(checks['gap_window_mm'], [lo, hi])
        selectable = [c for c in self.doc['cases'] if c['measured_gaps_in_window']]
        self.assertEqual(len(selectable), checks['combinations_with_measured_gaps_in_window'])
        self.assertEqual(len(self.doc['cases']), checks['combinations_evaluated'])
        for result in self.doc['results']:
            rows = [l for c in selectable for l in c['loaded']
                    if (l['installed_gravity'], l['case_pad_modulus_factor']) == (result['installed_gravity'], result['case_pad_modulus_factor'])]
            gaps = [v for l in rows for v in l['local_gap_mm'].values()]
            self.assertEqual(result['local_gap_range_mm'], [min(gaps), max(gaps)])
            self.assertEqual(result['rows_in_window'], [sum(lo <= min(l['local_gap_mm'].values()) and max(l['local_gap_mm'].values()) <= hi
                                                            for l in rows), len(rows)])
            self.assertAlmostEqual(result['margin_to_window_minimum_mm'], min(gaps) - lo, places=6)
        loaded = [r for r in self.doc['results'] if r['case_pad_modulus_factor'] > 0]
        holds = all(r['rows_in_window'][0] == r['rows_in_window'][1] for r in loaded)
        self.assertEqual(checks['inner_gap_window_holds_under_case_pad_load'], holds)
        self.assertEqual(any(item['id'] == 'PD20-CASE-PAD-GAP' for item in self.doc['open_items']), not holds)
        unloaded = [r for r in self.doc['results'] if r['case_pad_modulus_factor'] == 0]
        self.assertTrue(all(r['rows_in_window'][0] == r['rows_in_window'][1] for r in unloaded))

    def test_floating_condition_follows_from_the_contract(self):
        mount, floating = self.contract['mount'], self.doc['floating_condition']
        head = mount['washer_thickness'] + mount['screw_head_height']
        criterion = self.contract['plate']['minimum_measured_unpadded_conductor_clearance']
        compressed = self.doc['assumptions']['case_pad']['compressed_thickness_mm']
        self.assertAlmostEqual(floating['head_above_plate_outer_face_mm']['nominal'], head, places=6)
        self.assertEqual(floating['head_above_plate_outer_face_mm']['nominal'],
                         self.envelope['case_coupled_mode']['corner_screw_heads_above_plate_outer_face_mm'])
        self.assertAlmostEqual(floating['margin_over_criterion_mm']['nominal'], compressed - head - criterion, places=6)
        worst = compressed - head - mount['washer_thickness_tolerance'] - criterion
        self.assertAlmostEqual(floating['margin_over_criterion_mm']['with_washer_tolerance'], worst, places=6)
        self.assertEqual(floating['holds_at_assumed_compression'], worst >= 0)
        self.assertEqual(self.doc['checks']['plate_stays_clear_of_the_board'],
                         self.doc['checks']['minimum_plate_to_board_separation_mm'] >= criterion)


if __name__ == '__main__':
    unittest.main()
