"""PD20 mount envelope record: freshness, the three stated results and refusal of drifted inputs (stdlib)."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('mount_envelope', HERE / 'mount_envelope.py')
me = importlib.util.module_from_spec(spec)
spec.loader.exec_module(me)


class MountEnvelope(unittest.TestCase):
    def setUp(self):
        self.data = me.load()

    def test_committed_record_is_current(self):
        self.assertEqual(me.OUT.read_text(), me.render(me.compute(self.data)))

    def test_flush_mount_makes_the_receptacle_outermost_and_keeps_the_bound(self):
        centred, flush, screwed = me.compute(self.data)['plan_envelope']['variants']
        self.assertEqual(screwed['envelope_size_mm'], [110.5, 95.0])
        self.assertTrue(screwed['receptacle_is_outermost_on_usb_edge'] and screwed['bases_within_outline'])
        self.assertEqual(flush['envelope_size_mm'], [110.5, 95.0])
        self.assertTrue(flush['receptacle_is_outermost_on_usb_edge'])
        self.assertEqual(flush['receptacle_beyond_everything_else_mm'], 0.5)
        self.assertTrue(flush['within_envelope_bound'] and flush['bases_within_outline'])
        # The centred support stays a valid standalone mount but is reported, not hidden, as outside both results.
        self.assertEqual(centred['envelope_size_mm'], [116.0, 101.0])
        self.assertFalse(centred['receptacle_is_outermost_on_usb_edge'] or centred['within_envelope_bound'])

    def test_rear_maximum_covers_bare_board_and_optional_plate(self):
        rear = me.compute(self.data)['rear_face_heights_above_rear_surface_mm']
        self.assertEqual(rear['stated_maximum'], 6.6)
        self.assertEqual(rear['with_optional_cooling_plate']['screw_head_top_nominal'], 6.35)
        self.assertLessEqual(rear['with_optional_cooling_plate']['screw_head_top_with_recorded_tolerances'], 6.6)
        self.assertEqual(rear['bare_board']['j6_j7_tails_maximum'], 3.1)

    def test_case_coupled_stack_sets_the_standoff_rule_and_keeps_the_host_value_open(self):
        mode = me.compute(self.data)['case_coupled_mode']
        self.assertEqual(mode['stack_from_host_mounting_face_mm']['fixed_part_total'], 9.0)
        self.assertEqual(mode['corner_screw_heads_above_plate_outer_face_mm'], 2.15)
        self.assertGreaterEqual(mode['case_pad_assumed']['compressed_thickness_mm'], mode['compressed_pad_minimum_mm'])
        self.assertIsNone(mode['host_values']['zudo-osc-hole-field']['length_mm'])
        self.assertTrue(mode['state'].startswith('OPTION, NOT RUN'))
        # A host length under the tallest component-face item, or under the two bores plus web, is refused.
        for short in (14.0, 16.9):
            data = copy.deepcopy(self.data)
            data['standoff']['length']['host_values']['zudo-osc-hole-field']['length_mm'] = short
            with self.assertRaises(me.EnvelopeError):
                me.compute(data)
        data = copy.deepcopy(self.data)
        data['standoff']['length']['host_values']['zudo-osc-hole-field']['length_mm'] = 20.0
        self.assertEqual(me.compute(data)['case_coupled_mode']['host_values']['zudo-osc-hole-field']['length_mm'], 20.0)

    def test_drifted_inputs_are_refused(self):
        def broken(change):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(me.EnvelopeError):
                me.compute(data)
        broken(lambda d: d['b20']['corner_supports']['placements'].__setitem__('H7', [5, -6]))
        broken(lambda d: d['support_flush'].__setitem__('base_offset_mm', [2.0, 3.0]))
        broken(lambda d: d['b20'].__setitem__('outline_bounds_mm', [0, -13, 110, 85]))
        broken(lambda d: d['b20']['pd_stack'].__setitem__('point_transform', 'P(x,y) -> B(y+0.5,x+12)'))
        broken(lambda d: d['board_p']['usb'].__setitem__('opening_edge', 'x=0'))
        broken(lambda d: d['cooler']['plate'].__setitem__('thickness', 4.0))
        broken(lambda d: d['standoff']['host_end'].__setitem__('seat_diameter_mm', 12.0))
        broken(lambda d: d['cooler']['mount'].__setitem__('screw_head_height', 3.0))
        broken(lambda d: d['cooler']['plate'].__setitem__('bounds', [-1.0, -9.75, 109.75, 84.75]))

    def test_inputs_are_hash_listed(self):
        record = json.loads(me.OUT.read_text())
        self.assertEqual(sorted(record['inputs_sha256']), sorted(me.INPUTS.values()))


if __name__ == '__main__':
    unittest.main()
