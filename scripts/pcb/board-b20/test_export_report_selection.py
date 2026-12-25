"""Product-specific export report selection; no CAD/export or package writes."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('report_selection_exporter',
    Path(__file__).resolve().parents[1]/'export-jlcpcb.py')
exporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)


class ReportSelectionTests(unittest.TestCase):
    def test_pd20_contains_only_pd20_reports(self):
        self.assertEqual(exporter.power_report_files(('board-p','board-b20-draft')),
                         ('power-budget-b20.json','power-layout-b20.json'))

    def test_p15_preserves_existing_report_list(self):
        self.assertEqual(exporter.power_report_files(('board-p15','board-b')),
                         ('power-budget-p15.json','power-budget.md','power-layout.json'))

    def test_unreviewed_pairs_refused(self):
        for pair in [('board-p','board-b'),('board-p15','board-b20-draft'),
                     ('board-b20-draft','board-p'),('unknown','board-b')]:
            with self.subTest(pair=pair), self.assertRaisesRegex(ValueError,'No reviewed stack pairing'):
                exporter.power_report_files(pair)


class MechanicalPacketTests(unittest.TestCase):
    def test_p15_keeps_hc11_supports_at_the_original_path(self):
        self.assertEqual(exporter.mechanical_packet(('board-p15','board-b')), {'supports':'boards/board-b/supports'})

    def test_pd20_binds_the_selected_cooler_support_and_labels_hc11_historical(self):
        packet = exporter.mechanical_packet(('board-p','board-b20-draft'))
        self.assertNotIn('supports', packet)
        self.assertEqual(packet['historical-hc11-supports'], 'boards/board-b/supports')
        selected = {source for target, source in packet.items() if target.startswith('selected-support/')}
        for required in ('boards/board-b20-draft/cooling/mechanical.json',
                         'manufacturing/pd20-cooler/PD20-Cooler-A1-Drawings.pdf',
                         'manufacturing/pd20-cooler/cad/PD20-CS-A1.step',
                         'manufacturing/verification/pd20-cooler-a1-native-20261129/summary.json',
                         'manufacturing/verification/pd20-board-p-silk-20261215/cooler-assembly-check.json',
                         '3dp-files/pd20-corner-support/generated/pd20-corner-support-18mm-m3-7mm-bore.step'):
            self.assertIn(required, selected)
        for target, source in packet.items():
            self.assertTrue((exporter.ROOT/source).exists(), source)
            if target.startswith('selected-support/'):
                self.assertEqual(target, 'selected-support/'+source)
                self.assertNotIn('board-b/supports', source)
        self.assertIn('NOT the selected PD20 support', exporter.PD20_MECHANICAL_README)
        self.assertIn('7.0 mm blind bore', exporter.PD20_MECHANICAL_README)

    def test_unreviewed_pairs_refused(self):
        with self.assertRaisesRegex(ValueError,'No reviewed stack pairing'):
            exporter.mechanical_packet(('board-p','board-b'))

    def test_packaged_cooler_assembly_check_binds_the_current_pair_preview(self):
        import hashlib, json
        root = exporter.ROOT
        packet = exporter.mechanical_packet(('board-p','board-b20-draft'))
        check, = (source for source in packet.values() if source.endswith('/cooler-assembly-check.json'))
        report = json.loads((root/check).read_text())
        preview = root/'boards/board-b20-draft/assembly-preview/verification.json'
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['native_receipt'], str(preview.relative_to(root)))
        self.assertEqual(report['native_receipt_sha256'], hashlib.sha256(preview.read_bytes()).hexdigest())
        for name in ('board-p', 'board-b20-draft'):
            self.assertEqual(report['pcb_sha256'][name], exporter.digest(exporter.pcb_path(name)))


if __name__ == '__main__':unittest.main()
