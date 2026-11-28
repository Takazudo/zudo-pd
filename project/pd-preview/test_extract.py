"""Geometry regressions against retained native CAD receipts and mating datums."""
import copy
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

import extract


class PreviewGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = extract.extract()
        cls.boards = {b['id']: b for b in cls.data['boards']}
        cls.meshes = {key: extract.wrl_vertices(value['source']) for key, value in cls.data['models'].items()}

    def test_checked_in_projection_is_current(self):
        self.assertEqual(extract.OUTPUT.read_text(), extract.serialized(self.data))

    def test_variant_identity_and_double_sided_population(self):
        self.assertEqual({v['id']: v['boardIds'] for v in self.data['variants']}, {
            'pd15': ['board-b', 'board-p15'], 'pd20': ['board-b20-draft', 'board-p']})
        expected = {'board-b': (75, 0), 'board-p15': (23, 0),
                    'board-b20-draft': (294, 0), 'board-p': (44, 22)}  # B20 front-only since #337
        for bid, (total, rear) in expected.items():
            fitted = [f for f in self.boards[bid]['footprints'] if f['models'] and not f['dnp']]
            self.assertEqual(len(fitted), total, bid)
            self.assertEqual(sum(f['side'] == 'B.Cu' for f in fitted), rear, bid)
        for bid in ('board-p15', 'board-p'):
            dnp = {f['ref'] for f in self.boards[bid]['footprints'] if f['dnp']}
            self.assertEqual(dnp, {'D6', 'D7', 'R17', 'R18'}, bid)

    def test_all_model_placements_match_independent_native_receipts(self):
        # Native STEP bounds were retained before this viewer existed. They catch
        # unit, rotation-sign, board-side, model-offset and Z-datum regressions.
        compared = 0
        for b in self.data['boards']:
            for f in b['footprints']:
                if f['dnp'] or not f['models']:
                    continue
                self.assertIsNotNone(f['nativeBounds'], (b['id'], f['ref']))
                points = []
                for model in f['models']:
                    points.extend(extract.model_world_vertices(self.meshes[model['key']], model, f, b['thickness']))
                rendered = extract.points_bounds(points)
                delta = max(abs(a-b) for a, b in zip(rendered, f['nativeBounds']))
                # Mesh-vs-STEP rounding reaches 0.010088 mm on the retained R0603;
                # this is a renderer regression tolerance, not a physical fit limit.
                self.assertLess(delta, .012, (b['id'], f['ref'], delta))
                compared += 1
        self.assertEqual(compared, 436)

    def test_asymmetric_regulator_rejects_wrong_rotation_sign(self):
        b = self.boards['board-b']
        f = next(f for f in b['footprints'] if f['ref'] == 'U6')
        model = copy.deepcopy(f['models'][0])
        model['rotation'] = [-v for v in model['rotation']]
        points = extract.model_world_vertices(self.meshes[model['key']], model, f, b['thickness'])
        delta = max(abs(a-b) for a, b in zip(extract.points_bounds(points), f['nativeBounds']))
        self.assertGreater(delta, 2.6)

    def test_six_mating_pins_and_three_mounts_align_for_both_variants(self):
        for variant in self.data['variants']:
            base, module = [self.boards[x] for x in variant['boardIds']]
            jack = next(f for f in base['footprints'] if f['ref'] == 'J5')
            header = next(f for f in module['footprints'] if f['ref'] == 'JOUT1')
            left, right = ({p['number']: p for p in f['pads']} for f in (jack, header))
            self.assertEqual(set(left), {'1', '2', '3', '4', '5', '6'})
            for number, pad in right.items():
                mapped = extract.assemble_input_point([pad['x'], -pad['y'], 0])
                self.assertAlmostEqual(mapped[0], left[number]['x'], places=6)
                self.assertAlmostEqual(mapped[1], -left[number]['y'], places=6)
                self.assertEqual(mapped[2], 11.1)
            base_holes = {h['ref']: h for h in base['holes'] if not h['plated']}
            module_holes = {h['ref']: h for h in module['holes'] if not h['plated']}
            for input_ref, output_ref in (('MH1', 'H1'), ('MH2', 'H2'), ('MH3', 'H3')):
                p, q = module_holes[input_ref], base_holes[output_ref]
                mapped = extract.assemble_input_point([p['x'], -p['y'], 0])
                self.assertAlmostEqual(mapped[0], q['x'], places=6)
                self.assertAlmostEqual(mapped[1], -q['y'], places=6)
                self.assertEqual(p['diameter'], q['diameter'])

    def test_source_specific_thickness_and_usb_slots(self):
        self.assertEqual(self.boards['board-b20-draft']['thickness'], 1.59)
        self.assertEqual(self.boards['board-b20-draft']['declaredThickness'], 1.6)
        for bid in ('board-p15', 'board-p'):
            slots = [h for h in self.boards[bid]['holes'] if h['width'] != h['height']]
            self.assertEqual(len(slots), 4)
            for slot in slots:
                self.assertEqual(slot['ref'], 'J1')
                self.assertAlmostEqual(slot['width'], .6, places=5)
                self.assertAlmostEqual(slot['height'], 1.2, places=5)

    def test_copper_svg_is_self_contained_and_all_layers_exist(self):
        for bid, b in self.boards.items():
            expected = ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'] if bid == 'board-b20-draft' else ['F.Cu', 'B.Cu']
            self.assertEqual([layer['layer'] for layer in b['copper']], expected)
            for layer in b['copper']:
                root = ET.fromstring(layer['svg'])
                self.assertEqual(root.tag, '{http://www.w3.org/2000/svg}svg')
                self.assertNotIn('href=', layer['svg'])
                self.assertNotIn('<script', layer['svg'])
                self.assertGreater(len(list(root.iter())), 2)

    def test_external_model_resources_are_rejected(self):
        for construct in ('Inline', 'ImageTexture', 'MovieTexture', 'Transform'):
            with self.assertRaises(ValueError):
                extract.wrl_vertices(f'{construct} {{ url ["https://example.invalid/model"] }}')


if __name__ == '__main__':
    unittest.main()
