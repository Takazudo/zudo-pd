#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["shapely==2.1.2"]
# ///
"""Fast checks for the PD15-Cooler-A1 CAD generator (no CadQuery, no KiCad).

    uv run scripts/pcb/pd15-cooler/cad/test_cooler_cad.py

The byte-for-byte reproduction gate is `generate-cooler-cad.py --check`.
"""
import hashlib
import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from cooler_common import DEFAULT_BOARD_B, DEFAULT_BOARD_P15, DEFAULT_OUTPUT, ROOT, Contract, fmt, normalize_net  # noqa: E402
import pcb_geometry  # noqa: E402
import screens  # noqa: E402

sys.path.insert(0, str(ROOT / 'scripts/pcb'))
from board_b_layout import pd_to_board_b  # noqa: E402

CONTRACT = Contract()
BOARD = pcb_geometry.read_pcb(DEFAULT_BOARD_B)
P15 = pcb_geometry.read_pcb(DEFAULT_BOARD_P15)


class ContractGeometry(unittest.TestCase):
    def test_plate_is_one_polygon_matching_contract_area(self):
        plate = CONTRACT.plate_geom()
        self.assertEqual(plate.geom_type, 'Polygon')
        self.assertAlmostEqual(plate.area, CONTRACT.thermal['plate_upper_area_mm2'], delta=0.01)

    def test_cad_datum_and_mirror(self):
        self.assertEqual(CONTRACT.to_cad(*CONTRACT.hole('H11')['xy']), (99.2 - 8, 84 - 80.5))
        self.assertAlmostEqual(CONTRACT.to_cad(*CONTRACT.hole('H11')['xy'])[0], 91.2)
        self.assertAlmostEqual(CONTRACT.mirror_x(99.2), 10.8)

    def test_fmt_and_net_labels(self):
        self.assertEqual(fmt(110 - 99.2), '10.8')
        self.assertEqual(fmt(15.0), '15')
        self.assertEqual(normalize_net('-14.145 V PRE'), normalize_net('/DC-DC Conversion/-14.145V PRE'))

    def test_rotated_rect_pad(self):
        g = pcb_geometry.pad_shape('rect', (10, 10), (4, 2), 90)
        x0, y0, x1, y1 = g.bounds
        self.assertAlmostEqual(x1 - x0, 2)
        self.assertAlmostEqual(y1 - y0, 4)


class FinalBoard(unittest.TestCase):
    def test_cooler_holes_and_rule_areas_follow_contract(self):
        for h in CONTRACT.holes:
            fp = pcb_geometry.footprint(BOARD, h['ref'])
            self.assertAlmostEqual(fp['position'][0], h['xy'][0], places=6)
            self.assertAlmostEqual(fp['position'][1], h['xy'][1], places=6)
        names = sorted(z['name'] for z in BOARD['zones'] if z['rule_area'])
        self.assertEqual(names, sorted('PD15_COOLER_' + h['ref'] for h in CONTRACT.holes))

    def test_p15_projection_uses_stack_transform(self):
        outline = pcb_geometry.p15_projection(P15, pd_to_board_b)
        self.assertEqual(tuple(round(v, 6) for v in outline.bounds), (-0.5, 12.0, 39.5, 39.0))

    def test_screen_passes_on_final_board(self):
        plate = CONTRACT.plate_geom()
        result, patches = screens.geometric_screen(CONTRACT, BOARD, P15, plate, {'plate_volume_mm3': plate.area * 3})
        self.assertEqual(result['failures'], [])
        self.assertTrue(all(p['thermal_vias'] == 12 for p in patches))
        for p in result['patches']:
            self.assertAlmostEqual(p['connected_rear_fill_in_patch_mm2'], p['contract_recorded_connected_rear_fill_mm2'], delta=0.01)

    def test_thermal_rows_match_contract(self):
        rows = screens.thermal_table(CONTRACT, CONTRACT.plate_geom().area)['rows']
        self.assertTrue(all(r['matches_contract_to_0.1C'] for r in rows))
        self.assertTrue(math.isclose(rows[-1]['heat_into_plate_W'], CONTRACT.thermal['conditional_device_subtotal_W']))


class CommittedOutputs(unittest.TestCase):
    def test_receipt_hashes_match_committed_files(self):
        receipt = json.loads((DEFAULT_OUTPUT / 'generation-receipt.json').read_text())
        self.assertEqual(receipt['contract_sha256'], CONTRACT.sha256)
        self.assertEqual(receipt['inputs']['board_b_pcb']['sha256'], BOARD['sha256'])
        for row in receipt['outputs']:
            path = ROOT / row['path']
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), row['sha256'], row['path'])
        for png in (DEFAULT_OUTPUT / 'drawings').glob('*.png'):
            self.assertLess(png.stat().st_size, 600_000, png.name)


if __name__ == '__main__':
    unittest.main()
