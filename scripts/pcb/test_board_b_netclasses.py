#!/usr/bin/env python3
"""Saved Board B project agrees with the complete generated netclass policy (#341)."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
_spec = importlib.util.spec_from_file_location('configure_board_b', HERE / 'configure-board-b.py')
configure = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(configure)

SAVED = json.loads(configure.PROJECT.read_text())
PRE_RAILS = ['{slash}DC-DC Conversion{slash}+13.44V PRE',
             '{slash}DC-DC Conversion{slash}+6.519V PRE',
             '{slash}DC-DC Conversion{slash}-14.145V PRE']


def patterns(data):
    return data['net_settings']['netclass_patterns']


class BoardBNetclassPolicy(unittest.TestCase):
    def test_saved_project_matches_policy(self):
        self.assertEqual(configure.policy_errors(SAVED), [])

    def test_saved_project_is_generator_output(self):
        self.assertEqual(json.dumps(configure.apply_policy(SAVED), indent=2) + '\n', configure.PROJECT.read_text())

    def test_policy_shape(self):
        expected = configure.expected_assignments()
        self.assertEqual(len(configure.spec.NETS), 31)
        self.assertEqual(len(expected), 14)
        self.assertEqual(sum(v == 'PD feed' for v in expected.values()), 1)
        for rail in PRE_RAILS:
            self.assertEqual(expected[rail], 'Power')
        widths = {c['name']: c['track_width'] for c in SAVED['net_settings']['classes']}
        self.assertEqual(widths, {'Default': .25, 'Power': 1.0, 'PD feed': 1.5})
        for cls in SAVED['net_settings']['classes']:
            self.assertEqual((cls['clearance'], cls['via_diameter'], cls['via_drill']), (.25, 1.2, .6))

    def rejects(self, mutate, needle):
        data = copy.deepcopy(SAVED)
        mutate(data)
        errors = configure.policy_errors(data)
        self.assertTrue(any(needle in e for e in errors), errors)

    def test_rejects_literal_slash(self):
        def mutate(d):
            for p in patterns(d):
                if p['pattern'] == PRE_RAILS[0]:
                    p['pattern'] = 'slash'
        self.rejects(mutate, "'slash' names no current exact net")

    def test_rejects_unescaped_hierarchical_name(self):
        def mutate(d):
            for p in patterns(d):
                if p['pattern'] == PRE_RAILS[1]:
                    p['pattern'] = '/DC-DC Conversion/+6.519V PRE'
        self.rejects(mutate, 'names no current exact net')

    def test_rejects_missing_hierarchical_rail(self):
        def mutate(d):
            d['net_settings']['netclass_patterns'] = [p for p in patterns(d) if p['pattern'] != PRE_RAILS[2]]
        self.rejects(mutate, 'missing assignment ' + repr(PRE_RAILS[2]))

    def test_rejects_duplicate_assignment(self):
        self.rejects(lambda d: patterns(d).append({'netclass': 'Power', 'pattern': 'GND'}), "duplicate assignment for 'GND'")

    def test_rejects_undefined_class(self):
        def mutate(d):
            patterns(d)[0]['netclass'] = 'Fat'
        self.rejects(mutate, "undefined class 'Fat'")

    def test_rejects_wildcard_or_signal_promotion(self):
        self.rejects(lambda d: patterns(d).append({'netclass': 'Power', 'pattern': '*'}), "'*' names no current exact net")
        self.rejects(lambda d: patterns(d).append({'netclass': 'Power', 'pattern': 'ATT'}), "unexpected non-default assignment 'ATT'")

    def test_rejects_wrong_class_and_width(self):
        def wrong_class(d):
            for p in patterns(d):
                if p['pattern'] == '+15V INPUT':
                    p['netclass'] = 'Power'
        self.rejects(wrong_class, "'+15V INPUT' assigned 'Power', expected 'PD feed'")

        def wrong_width(d):
            next(c for c in d['net_settings']['classes'] if c['name'] == 'Power')['track_width'] = .5
        self.rejects(wrong_width, 'Power.track_width=0.5')

    def test_rejects_missing_class_and_rule(self):
        def drop_feed(d):
            d['net_settings']['classes'] = [c for c in d['net_settings']['classes'] if c['name'] != 'PD feed']
        self.rejects(drop_feed, 'classes')

        def loosen(d):
            d['board']['design_settings']['rules']['min_clearance'] = .1
        self.rejects(loosen, 'rules.min_clearance')

    def test_apply_policy_repairs_corruption(self):
        data = copy.deepcopy(SAVED)
        data['net_settings']['netclass_patterns'] = [p for p in patterns(data) if p['pattern'] not in PRE_RAILS]
        patterns(data).insert(2, {'netclass': 'Power', 'pattern': 'slash'})
        self.assertTrue(configure.policy_errors(data))
        self.assertEqual(configure.policy_errors(configure.apply_policy(data)), [])


if __name__ == '__main__':
    unittest.main()
