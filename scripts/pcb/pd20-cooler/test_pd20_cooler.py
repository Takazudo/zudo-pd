#!/usr/bin/env python3
"""Host freshness and binding gate for PD20-Cooler-A1 (stdlib only; no KiCad, no CAD stack).

    python3 -m unittest discover -s scripts/pcb/pd20-cooler -p 'test_*.py'

It proves that the committed B20 PCB, contract, native receipts, CAD outputs, assembly
check and published drawings still bind each other, so an edit to any of them without
regenerating the others fails. It does not re-run KiCad or CadQuery and is not native
or physical acceptance.
"""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/schgen'))
from sexp import atom, find_all, load  # noqa: E402

CONTRACT = ROOT / 'boards/board-b20-draft/cooling/mechanical.json'
B20 = ROOT / 'boards/board-b20-draft/board-b20-draft.kicad_pcb'
BOARD_P = ROOT / 'boards/board-p/board-p.kicad_pcb'
NATIVE = ROOT / 'manufacturing/verification/pd20-cooler-a1-native-20261129'
CURRENT = ROOT / 'manufacturing/verification/pd20-board-p-silk-20261215'
CAD = ROOT / 'manufacturing/pd20-cooler'
PUBLISHED = ROOT / 'doc/public/assets/pd20-cooler'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class ContractAndBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = json.loads(CONTRACT.read_text())
        cls.tree = load(B20)

    def test_contract_is_pd20_only(self):
        self.assertEqual((self.contract['product'], self.contract['revision']), ('PD20', 'PD20-Cooler-A1'))
        self.assertNotIn('board-b/board-b.kicad_pcb', json.dumps(self.contract['scope']['board_b20']))
        placements = json.loads((ROOT / 'boards/board-b20-draft/mechanical.json').read_text())['corner_supports']['placements']
        for mount in self.contract['mounts']:
            self.assertEqual(placements[mount['ref']], mount['xy'], mount['ref'])

    def test_contract_binds_the_pd20_corner_support(self):
        source = self.contract['mount']['support']['source']
        self.assertEqual(sha(ROOT / source['spec']), source['spec_sha256'])
        self.assertEqual(sha(ROOT / source['stl']), source['stl_sha256'])
        spec = json.loads((ROOT / source['spec']).read_text())
        self.assertEqual(spec['screw_bore']['total_blind_depth_mm'], self.contract['mount']['support']['blind_bore_depth'])
        self.assertEqual(sha(ROOT / spec['screw_bore']['aperture_reference']), spec['screw_bore']['aperture_reference_sha256'])

    def test_saved_board_has_all_layer_rule_areas(self):
        found = {}
        for zone in find_all(self.tree, 'zone'):
            names = find_all(zone, 'name')
            name = atom(names[0][1]) if names else ''
            if name.startswith('PD20_COOLER_'):
                layers = sorted(atom(x) for node in find_all(zone, 'layers') + find_all(zone, 'layer') for x in node[1:])
                found[name] = layers
        self.assertEqual(sorted(found), [f'PD20_COOLER_{r}' for r in ('H4', 'H5', 'H6', 'H7')])
        for name, layers in found.items():
            self.assertEqual(layers, ['B.Cu', 'F.Cu', 'In1.Cu', 'In2.Cu'], name)

    def test_removed_vias_are_absent(self):
        vias = {tuple(round(float(atom(v)), 3) for v in find_all(n, 'at')[0][1:3]) for n in self.tree
                if isinstance(n, list) and n and atom(n[0]) == 'via'}
        for via in self.contract['removed_vias']['vias']:
            self.assertNotIn(tuple(via['at']), vias)


class Receipts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # November drawings and B20 native reports identify the exact PCB they
        # used. Require the locked original AND the verified artwork-only delta
        # to the current PCB. The current complete-assembly report binds both
        # current PCB hashes directly.
        verifier = runpy.run_path(str(ROOT / 'scripts/pcb/pd20-order/verify-p-silkscreen.py'))
        cls.drawing_p_sha = verifier['check']()

    def test_native_summary_binds_current_bytes(self):
        summary = json.loads((NATIVE / 'summary.json').read_text())
        self.assertEqual(summary['status'], 'PASS')
        self.assertTrue(all(summary['checks'].values()), summary['checks'])
        self.assertEqual(summary['b20_sha256'], sha(B20))
        self.assertEqual(summary['board_p_sha256'], self.drawing_p_sha)
        self.assertEqual(summary['baseline_b20_sha256'], json.loads(CONTRACT.read_text())['provenance']['baseline_b20_sha256'])
        for path, digest in summary['source_sha256'].items():
            self.assertEqual(sha(ROOT / path), digest, path)

    def test_receipts_record_no_absolute_paths(self):
        for path in list(NATIVE.iterdir()) + [CURRENT / 'cooler-assembly-check.json',
                                              ROOT / 'boards/board-b20-draft/refill-finalization.json']:
            text = path.read_text(errors='ignore')
            self.assertNotIn(str(ROOT), text, path.name)
            self.assertNotIn('/home/', text, path.name)

    def test_refill_receipt_binds_current_board(self):
        receipt = json.loads((ROOT / 'boards/board-b20-draft/refill-finalization.json').read_text())
        self.assertEqual(receipt['pcb_sha256'], sha(B20))

    def test_cad_receipt_binds_inputs_and_outputs(self):
        receipt = json.loads((CAD / 'generation-receipt.json').read_text())
        self.assertEqual(receipt['contract_sha256'], sha(CONTRACT))
        self.assertEqual(ROOT / receipt['inputs']['board_p_pcb']['path'], BOARD_P)
        for name, row in receipt['inputs'].items():
            expected = self.drawing_p_sha if name == 'board_p_pcb' else sha(ROOT / row['path'])
            self.assertEqual(expected, row['sha256'], name)
        for path, digest in receipt['generator']['files'].items():
            self.assertEqual(sha(ROOT / path), digest, path)
        for row in receipt['outputs']:
            self.assertEqual(sha(ROOT / row['path']), row['sha256'], row['path'])

    def test_assembly_check_binds_current_bytes(self):
        self.check_assembly(NATIVE, self.drawing_p_sha)
        self.check_assembly(CURRENT, sha(BOARD_P))

    def check_assembly(self, directory, board_p_sha):
        report = json.loads((directory / 'cooler-assembly-check.json').read_text())
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['pcb_sha256'], {'board-b20-draft': sha(B20), 'board-p': board_p_sha})
        self.assertEqual(report['contract_sha256'], sha(CONTRACT))
        self.assertEqual(report['plate_step_sha256'], sha(CAD / 'cad/PD20-plate-A1.step'))
        self.assertTrue(report['negative_controls'] and all(c['rejected'] and c['reason_matches'] for c in report['negative_controls']))
        self.assertEqual(report['checker_sha256'], sha(ROOT / 'scripts/pcb/pd20-cooler/check-cooler-assembly.py'))

    def test_published_drawings_are_byte_copies(self):
        published = sorted(p for p in PUBLISHED.iterdir() if p.suffix in ('.svg', '.png'))
        self.assertTrue(published)
        for path in published:
            self.assertEqual(sha(path), sha(CAD / 'drawings' / path.name), path.name)


if __name__ == '__main__':
    unittest.main()
