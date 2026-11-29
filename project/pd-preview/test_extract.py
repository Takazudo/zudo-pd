"""Geometry regressions against retained native CAD receipts and mating datums."""
import copy
import hashlib
import json
import re
import struct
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
        self.assertEqual(extract.OUTPUT.read_text(encoding='utf-8'), extract.serialized(self.data))

    def test_conversion_board_bounds_come_from_source(self):
        expected = {'pd15': ('board-b', 110, 85), 'pd20': ('board-b20-draft', 110, 95)}
        for variant in self.data['variants']:
            bid, width, height = expected[variant['id']]
            self.assertEqual(variant['conversionBoardId'], bid)
            x0, y0, x1, y1 = self.boards[bid]['bounds']
            self.assertEqual((x1 - x0, y1 - y0), (width, height), bid)
        # Footer text is produced from bounds at run time; the shell carries no literal size.
        shell = (extract.ROOT / 'project/pd-preview/shell.html').read_text(encoding='utf-8')
        foot = re.search(r'<div class="panel-foot">(.*?)</div>', shell, re.S).group(1)
        self.assertIn('<strong id="panel-foot-size">—</strong>', foot)
        self.assertNotRegex(foot, r'\d+(?:\.\d+)?\s*[×x]\s*\d+')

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

    def test_pd20_cooler_inputs_are_hash_bound_and_separate(self):
        self.assertEqual(set(self.data['accessories']), {'pd15', 'pd20'})
        cooler = self.data['accessories']['pd20']
        self.assertEqual((cooler['product'], cooler['revision']), ('PD20', 'PD20-Cooler-A1'))
        self.assertEqual(cooler['legs']['source'], extract.PD20_SUPPORT_SPEC)
        self.assertEqual(cooler['legs']['boreDepth'], 7.0)
        for relative in (extract.PD20_COOLER, extract.PD20_PLATE_STL, extract.PD20_SUPPORT_SPEC):
            digest = hashlib.sha256((extract.ROOT / relative).read_bytes()).hexdigest()
            self.assertEqual(self.data['inputs'].get(relative), digest, relative)
        self.assertEqual(cooler['plate']['sha256'], self.data['inputs'][extract.PD20_PLATE_STL])
        self.assertEqual(cooler['contractSha256'], self.data['inputs'][extract.PD20_COOLER])
        pd15_only = {extract.COOLER, extract.PLATE_STL}
        pd20_only = {extract.PD20_COOLER, extract.PD20_PLATE_STL}
        self.assertFalse(pd15_only & set(self.data['variantInputs']['pd20']))
        self.assertFalse(pd20_only & set(self.data['variantInputs']['pd15']))

    def test_pd20_cooler_mounts_are_the_b20_corner_supports(self):
        cooler = self.data['accessories']['pd20']
        contract = json.loads((extract.ROOT / extract.PD20_COOLER).read_text(encoding='utf-8'))
        b20 = json.loads((extract.ROOT / 'boards/board-b20-draft/mechanical.json').read_text(encoding='utf-8'))
        expected = {ref: tuple(xy) for ref, xy in b20['corner_supports']['placements'].items()}
        self.assertEqual({m['ref']: (m['x'], m['y']) for m in cooler['mounts']}, expected)
        self.assertEqual({leg['ref']: (leg['x'], leg['y']) for leg in cooler['legs']['positions']}, expected)
        holes = {(h['x'], h['y']): h for h in self.boards['board-b20-draft']['holes'] if h['ref'] in expected}
        for xy in expected.values():
            self.assertIn(xy, holes)
            self.assertFalse(holes[xy]['plated'])
        self.assertEqual({p['id']: tuple(p['center']) for p in cooler['pads']},
                         {p['id']: tuple(p['center']) for p in contract['pad']['patches']})
        seat = cooler['installed']['translationZ']
        stack = contract['installed_stack_mm']
        self.assertEqual(extract.installed_range(cooler['nativeZ']['plate'], seat), stack['plate'])
        self.assertEqual(extract.installed_range(cooler['nativeZ']['screw_head'], seat), stack['screw_head'])
        self.assertIn('U2', cooler['noPadDevices'])

    def test_cooler_inputs_are_hash_bound_to_pd15(self):
        cooler = self.data['accessories']['pd15']
        for relative in (extract.COOLER, extract.LEG_SPEC, extract.PLATE_STL):
            digest = hashlib.sha256((extract.ROOT / relative).read_bytes()).hexdigest()
            self.assertEqual(self.data['inputs'].get(relative), digest, relative)
        self.assertEqual(extract.PLATE_STL, 'manufacturing/pd15-cooler/cad/PD15-plate-A1.stl')
        self.assertEqual(cooler['plate']['path'], extract.PLATE_STL)
        self.assertEqual(cooler['plate']['sha256'], self.data['inputs'][extract.PLATE_STL])
        self.assertEqual(cooler['contractSha256'], self.data['inputs'][extract.COOLER])
        self.assertEqual(cooler['legs']['sha256'], self.data['inputs'][extract.LEG_SPEC])
        self.assertEqual(extract.RECEIPTS['pd15'], 'boards/board-b/assembly-preview-p15-a1/verification.json')
        self.assertEqual(self.boards['board-b']['nativeReceipt'], extract.RECEIPTS['pd15'])

    def test_retained_receipts_still_reject_a_changed_board(self):
        receipt = json.loads((extract.ROOT / extract.RECEIPTS['pd15']).read_text(encoding='utf-8'))
        self.assertEqual(receipt['pcb_sha256']['board-b'], self.boards['board-b']['sha256'])
        previous = json.loads((extract.ROOT / 'boards/board-b/assembly-preview-p15/verification.json').read_text(encoding='utf-8'))
        self.assertNotEqual(previous['pcb_sha256']['board-b'], self.boards['board-b']['sha256'])

    def test_cooler_mounts_match_contract_and_board_holes(self):
        cooler = self.data['accessories']['pd15']
        expected = {'H8': (15, 21.5), 'H9': (77, 4), 'H10': (11.5, 80.5), 'H11': (99.2, 80.5)}
        self.assertEqual({m['ref']: (m['x'], m['y']) for m in cooler['mounts']}, expected)
        holes = {h['ref']: h for h in self.boards['board-b']['holes'] if not h['plated']}
        for ref, (x, y) in expected.items():
            self.assertAlmostEqual(holes[ref]['x'], x, places=6)
            self.assertAlmostEqual(holes[ref]['y'], y, places=6)
            self.assertAlmostEqual(holes[ref]['diameter'], 3.2, places=6)
        legs = {leg['ref']: (leg['x'], leg['y']) for leg in cooler['legs']['positions']}
        self.assertEqual(set(legs), {'H4', 'H5', 'H6', 'H7'})
        for ref, (x, y) in legs.items():
            self.assertAlmostEqual(holes[ref]['x'], x, places=6)
            self.assertAlmostEqual(holes[ref]['y'], y, places=6)
        pads = {p['id']: (p['device'], tuple(p['center']), tuple(p['size']), p['shownThickness'], p['freeThickness']) for p in cooler['pads']}
        self.assertEqual(pads, {'P6': ('U6', (70.444, 16), (14, 16), 1.2, 1.524), 'P7': ('U7', (73.444, 34), (14, 16), 1.2, 1.524),
                                'P8': ('U8', (73.444, 59.5), (14, 16), 1.2, 1.524), 'P4': ('U4', (18.34, 60), (14, 16), 1.2, 1.524)})
        self.assertIn('U3', cooler['noPadDevices'])

    def test_installed_stack_heights(self):
        cooler = self.data['accessories']['pd15']
        seat = cooler['installed']['translationZ']
        self.assertEqual((cooler['installed']['rotationXDegrees'], seat), (180, 18))
        installed = {key: extract.installed_range(value, seat) for key, value in cooler['nativeZ'].items()}
        self.assertEqual(installed, {
            'front_washer': [17.5, 18], 'screw_head': [16.2, 17.5], 'screw_shaft': [17.5, 27.5],
            'stop_flange': [19.6, 20.8], 'stop_pilot': [18.3, 19.6], 'pad': [19.6, 20.8], 'plate': [20.8, 23.8],
            'rear_washer': [23.8, 24.3], 'nut': [24.3, 25.9], 'leg': [0, 18]})
        self.assertEqual(extract.installed_range([0, -self.boards['board-b']['thickness']], seat), [18, 19.6])
        p15 = self.boards['board-p15']
        top = p15['transform']['translation'][2]
        self.assertEqual(extract.installed_range([top, top + p15['thickness']], seat), [5.3, 6.9])
        point = extract.assemble_input_point([10, -5, 0])
        self.assertEqual(point[:2], [5 - .5, -10 - 12])

    def test_plate_mesh_contact_face_and_mount_holes(self):
        cooler = self.data['accessories']['pd15']
        plate = cooler['plate']
        self.assertEqual(plate['nativeTranslation'], [8, -84, -5.8])
        self.assertEqual(plate['contactFaceZ'], -2.8)
        vertices, triangles = extract.unpack_mesh(plate['mesh'])
        source_vertices, source_triangles = extract.read_binary_stl((extract.ROOT / extract.PLATE_STL).read_bytes())
        self.assertEqual(len(vertices), len(source_vertices))
        self.assertEqual(len(triangles), len(source_triangles))
        tx, ty, tz = plate['nativeTranslation']
        native = [(x + tx, y + ty, z + tz) for x, y, z in vertices]
        bounds = extract.points_bounds(native)
        for actual, expected in zip(bounds, [8, -84, -5.8, 102, -1, -2.8]):
            self.assertAlmostEqual(actual, expected, places=4)
        contact = [t for t in triangles if all(abs(native[i][2] + 2.8) < 1e-5 for i in t)]
        self.assertGreater(len(contact), 100)

        def covered(px, py):
            for t in contact:
                (ax, ay, _), (bx, by, _), (cx, cy, _) = (native[i] for i in t)
                d1 = (px - bx) * (ay - by) - (ax - bx) * (py - by)
                d2 = (px - cx) * (by - cy) - (bx - cx) * (py - cy)
                d3 = (px - ax) * (cy - ay) - (cx - ax) * (py - ay)
                if not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0)):
                    return True
            return False
        for mount in cooler['mounts']:
            x, y = mount['x'], -mount['y']
            self.assertFalse(covered(x, y), mount['ref'])
            radii = [((p[0] - x) ** 2 + (p[1] - y) ** 2) ** .5 for p in native if abs(p[2] + 2.8) < 1e-5]
            rim = [r for r in radii if r < 2.5]
            self.assertTrue(rim, mount['ref'])
            # Plate holes are the contract's Ø2.6; a stale/moved hole breaks this concentricity.
            self.assertLess(max(abs(r - 1.3) for r in rim), .02, (mount['ref'], min(rim), max(rim)))
        for pad in cooler['pads']:
            self.assertTrue(covered(pad['center'][0], -pad['center'][1]), pad['id'])

    def test_accessories_are_not_electrical_identities(self):
        text = json.dumps(self.data['accessories'])
        self.assertNotIn('PD15-AG-A1', text)
        self.assertNotIn('gauge', json.dumps(self.data['accessories']['pd15']['hardware']).lower())
        self.assertNotIn('alignment_tool', text)
        accessory_names = {'PD15-CS-A1', 'PD15-FW-A1', 'PD20-CS-A1', 'SPE-M2', 'SPE-2-W', 'GAP PAD', 'ISO 7380'}
        for board in self.data['boards']:
            for footprint in board['footprints']:
                identity = ' '.join(str(footprint[k]) for k in ('value', 'mpn', 'lcsc', 'footprint'))
                self.assertFalse(any(name in identity for name in accessory_names), (board['id'], footprint['ref']))

    def test_stl_reader_rejects_malformed_input(self):
        with self.assertRaises(ValueError):
            extract.read_binary_stl(b'\0' * 83)
        with self.assertRaises(ValueError):
            extract.read_binary_stl(b'\0' * 80 + struct.pack('<I', 2) + b'\0' * 50)
        triangle = b'\0' * 80 + struct.pack('<I', 1) + struct.pack('<12f', 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0) + b'\0\0'
        vertices, triangles = extract.read_binary_stl(triangle)
        self.assertEqual((len(vertices), triangles), (3, [[0, 1, 2]]))

    def test_variant_input_lists_keep_each_cooler_to_its_product(self):
        lists = self.data['variantInputs']
        pd15_cooler = {extract.COOLER, extract.PLATE_STL}
        pd20_cooler = {extract.PD20_COOLER, extract.PD20_PLATE_STL}
        self.assertTrue(pd15_cooler | {extract.LEG_SPEC} <= set(lists['pd15']))
        self.assertTrue(pd20_cooler | {extract.PD20_SUPPORT_SPEC} <= set(lists['pd20']))
        self.assertNotIn(extract.LEG_SPEC, lists['pd20'])
        self.assertFalse(pd15_cooler & set(lists['pd20']))
        self.assertFalse(pd20_cooler & set(lists['pd15']))
        self.assertIn(extract.RECEIPTS['pd20'], lists['pd20'])
        self.assertNotIn(extract.RECEIPTS['pd15'], lists['pd20'])
        self.assertNotIn('boards/board-b/board-b.kicad_pcb', lists['pd20'])

    def test_built_pages_embed_only_their_own_cooler(self):
        page = (extract.ROOT / 'doc/public/assets/pd-preview/pd20-3d.html').read_text(encoding='utf-8')
        match = re.search(r'<script id="preview-data" type="application/json">(.*?)</script>', page, re.S)
        embedded = json.loads(match[1])
        self.assertEqual(set(embedded['inputs']), set(self.data['variantInputs']['pd20']))
        self.assertEqual((embedded['accessories']['product'], embedded['accessories']['revision']), ('PD20', 'PD20-Cooler-A1'))
        self.assertNotIn('variantInputs', embedded)
        for relative in (extract.COOLER, extract.PLATE_STL, extract.RECEIPTS['pd15']):
            self.assertNotIn(relative, page)
            self.assertNotIn(self.data['inputs'][relative], page)
        self.assertIn(self.data['inputs'][extract.PD20_PLATE_STL], page)
        for marker in ('id="cooler-section"', 'id="accessory-source-block"'):
            self.assertIn(marker, page)
        self.assertNotIn('@@COOLER', page)
        pd15 = (extract.ROOT / 'doc/public/assets/pd-preview/pd15-3d.html').read_text(encoding='utf-8')
        self.assertIn('id="cooler-section"', pd15)
        self.assertIn(self.data['inputs'][extract.PLATE_STL], pd15)
        for relative in (extract.PD20_COOLER, extract.PD20_PLATE_STL):
            self.assertNotIn(relative, pd15)
            self.assertNotIn(self.data['inputs'][relative], pd15)
        self.assertNotIn('@@COOLER', pd15)

    def test_external_model_resources_are_rejected(self):
        for construct in ('Inline', 'ImageTexture', 'MovieTexture', 'Transform'):
            with self.assertRaises(ValueError):
                extract.wrl_vertices(f'{construct} {{ url ["https://example.invalid/model"] }}')


if __name__ == '__main__':
    unittest.main()
