import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/schgen'))
from sexp import atom, find_all, load  # noqa: E402

TABLE = json.loads((ROOT / 'scripts/pcb/jlc-cpl-rotation-corrections.json').read_text())['corrections']
PCB = {'board-p': ROOT / 'boards/board-p/board-p.kicad_pcb'}


def footprints(path):
    out = {}
    for fp in find_all(load(path), 'footprint'):
        fields = {atom(p[1]): atom(p[2]) for p in find_all(fp, 'property')}
        out[fields['Reference']] = (atom(fp[1]).split(':')[-1], atom(find_all(fp, 'layer')[0][1]), fields.get('LCSC', ''))
    return out


class RotationCorrectionTableTest(unittest.TestCase):
    def test_rows_match_the_current_placements(self):
        for board in {row['board'] for row in TABLE}:
            fps = footprints(PCB[board])
            for row in (r for r in TABLE if r['board'] == board):
                with self.subTest(board=board, ref=row['ref']):
                    footprint, layer, lcsc = fps[row['ref']]
                    self.assertEqual(footprint, row['footprint'])
                    self.assertEqual(layer, 'B.Cu' if row['side'] == 'bottom' else 'F.Cu')
                    self.assertEqual(lcsc, row['lcsc'])
                    self.assertIn(row['offset_deg'], (90, 180, 270))
                    self.assertTrue(row['evidence'].strip())

    def test_each_placement_is_corrected_once(self):
        keys = [(r['board'], r['ref']) for r in TABLE]
        self.assertEqual(len(keys), len(set(keys)))


if __name__ == '__main__':
    unittest.main()
