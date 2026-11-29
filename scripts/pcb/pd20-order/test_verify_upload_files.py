"""Refusal and pass checks for verify-upload-files.py on synthetic packages and the committed package.

run: python3 -m unittest discover -s scripts/pcb/pd20-order -p 'test_*.py'
"""
import hashlib, importlib.util, io, json, tempfile, unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('vuf', HERE / 'verify-upload-files.py')
vuf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vuf)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Package:
    """A minimal release folder: six upload files, manifest.json and SHA256SUMS."""

    def __init__(self, root):
        self.root = Path(root)
        self.files = {relative: f'content of {relative}\n'.encode() for relative in vuf.UPLOAD_FILES}
        self.files['board-p/excluded.csv'] = b'Designator,Reason\n'
        self.manifest = {'boards': [{'board': b} for b in vuf.BOARDS],
                         'artifact_hashes': {r: sha(d) for r, d in self.files.items()}}
        self.extra_sum_lines = []

    def write(self, manifest_sum=None):
        for relative, data in self.files.items():
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        manifest_bytes = json.dumps(self.manifest).encode()
        (self.root / 'manifest.json').write_bytes(manifest_bytes)
        lines = [f'{sha(d)}  {r}' for r, d in self.files.items()]
        lines.append(f'{manifest_sum or sha(manifest_bytes)}  manifest.json')
        lines += self.extra_sum_lines
        (self.root / 'SHA256SUMS').write_text('\n'.join(lines) + '\n')
        return self.root


class VerifyUploadFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pkg = Package(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def refuse(self, pattern):
        with self.assertRaisesRegex(vuf.Refusal, pattern):
            vuf.check(self.pkg.root)

    def test_clean_package_passes_with_exactly_six_files(self):
        results = vuf.check(self.pkg.write())
        self.assertEqual([r for r, _ in results], list(vuf.UPLOAD_FILES))
        self.assertEqual(len(results), 6)

    def test_missing_upload_file_is_refused(self):
        self.pkg.write()
        (self.pkg.root / 'board-b20-draft/cpl.csv').unlink()
        self.refuse('missing file: board-b20-draft/cpl.csv')

    def test_tampered_upload_file_is_refused(self):
        self.pkg.write()
        (self.pkg.root / 'board-p/bom.csv').write_bytes(b'tampered\n')
        self.refuse('bytes differ from the package lock: board-p/bom.csv')

    def test_duplicate_checksum_entry_is_refused(self):
        self.pkg.extra_sum_lines = [f'{"0" * 64}  board-p/cpl.csv']
        self.pkg.write()
        self.refuse('lists board-p/cpl.csv more than once')

    def test_manifest_and_checksum_disagreement_is_refused(self):
        self.pkg.manifest['artifact_hashes']['board-b20-draft/board-b20-draft-gerbers.zip'] = '1' * 64
        self.pkg.write()
        self.refuse('manifest and SHA256SUMS disagree for board-b20-draft/board-b20-draft-gerbers.zip')

    def test_manifest_not_matching_its_checksum_is_refused_first(self):
        self.pkg.write(manifest_sum='2' * 64)
        (self.pkg.root / 'board-p/bom.csv').write_bytes(b'also tampered\n')
        self.refuse('manifest.json does not match its SHA256SUMS entry')

    def test_missing_checksum_entry_is_refused(self):
        self.pkg.write()
        sums = self.pkg.root / 'SHA256SUMS'
        sums.write_text(''.join(l + '\n' for l in sums.read_text().splitlines() if not l.endswith('  board-p/cpl.csv')))
        self.refuse('no entry for board-p/cpl.csv')

    def test_missing_manifest_lock_is_refused(self):
        del self.pkg.manifest['artifact_hashes']['board-p/board-p-gerbers.zip']
        self.pkg.write()
        self.refuse('manifest artifact_hashes has no entry for board-p/board-p-gerbers.zip')

    def test_invalid_checksum_paths_are_refused(self):
        for bad in ('../outside.csv', '/abs/bom.csv', 'board-p/./bom.csv', 'board-p\\bom.csv'):
            with self.subTest(bad=bad):
                self.pkg.extra_sum_lines = [f'{"3" * 64}  {bad}']
                self.pkg.write()
                self.refuse('invalid path')

    def test_malformed_checksum_line_is_refused(self):
        self.pkg.extra_sum_lines = ['not a checksum line']
        self.pkg.write()
        self.refuse('is not')

    def test_malformed_manifest_types_fail_cleanly(self):
        for manifest in ([], {'boards': [{}], 'artifact_hashes': {}}, {'boards': [], 'artifact_hashes': []}):
            with self.subTest(manifest=manifest):
                self.pkg.manifest = manifest
                self.pkg.write()
                self.refuse('expected boards / artifact_hashes structure')

    def test_unexpected_manifest_is_refused_when_pinned(self):
        self.pkg.write()
        with self.assertRaisesRegex(vuf.Refusal, 'not the expected export'):
            vuf.check(self.pkg.root, expected_manifest='4' * 64)

    def test_symlinked_checksum_file_is_refused(self):
        self.pkg.write()
        sums = self.pkg.root / 'SHA256SUMS'
        real = self.pkg.root / 'real-sums'
        sums.rename(real)
        sums.symlink_to(real)
        self.refuse('symlink')

    def test_wrong_board_set_is_refused(self):
        self.pkg.manifest['boards'] = [{'board': 'board-p15'}, {'board': 'board-b'}]
        self.pkg.write()
        self.refuse('expected exactly')

    def test_symlink_escaping_release_is_refused(self):
        self.pkg.write()
        outside = Path(self.tmp.name).parent / f'{Path(self.tmp.name).name}-outside.csv'
        outside.write_bytes(self.pkg.files['board-p/cpl.csv'])
        self.addCleanup(outside.unlink)
        target = self.pkg.root / 'board-p/cpl.csv'
        target.unlink()
        target.symlink_to(outside)
        self.refuse('outside the release folder')

    def test_cli_failure_states_scope_and_exit_code(self):
        self.pkg.write()
        (self.pkg.root / 'board-p/bom.csv').write_bytes(b'tampered\n')
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(vuf.main(['--release', str(self.pkg.root)]), 1)
        self.assertIn('UPLOAD FILE INTEGRITY: FAIL', err.getvalue())
        self.assertIn('NOT a complete engineering replay', err.getvalue())

    def test_committed_package_passes(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(vuf.main([]), 0)
        self.assertIn('UPLOAD FILE INTEGRITY: PASS (6/6', out.getvalue())
        self.assertIn(f'active pinned manifest {vuf.EXPECTED_MANIFEST_SHA256[:8]}… matched', out.getvalue())
        self.assertIn('pd20-cooler-a1-review-20261130', out.getvalue())
        self.assertNotIn('940e805f', out.getvalue())
        self.assertNotIn('populated-stack.step', out.getvalue())

    def test_default_pin_is_the_active_package_manifest(self):
        self.assertEqual(vuf.DEFAULT_RELEASE.name, 'pd20-cooler-a1-review-20261130')
        self.assertEqual(sha((vuf.DEFAULT_RELEASE / 'manifest.json').read_bytes()), vuf.EXPECTED_MANIFEST_SHA256)
        self.assertNotIn(vuf.EXPECTED_MANIFEST_SHA256, vuf.HISTORICAL_MANIFEST_SHA256.values())

    # The gate reads only the active and the 2026-11-22 package; the 2026-11-20 package's pin is checked by name only.
    HISTORICAL = 'pd20-sourcing-review-20261122'

    def test_active_pin_rejects_another_package(self):
        with self.assertRaisesRegex(vuf.Refusal, 'not the expected export'):
            vuf.check(vuf.RELEASES / self.HISTORICAL, vuf.EXPECTED_MANIFEST_SHA256)

    def test_historical_package_remains_checkable_against_its_own_pin(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(vuf.main(['--release', str(vuf.RELEASES / self.HISTORICAL)]), 0)
        self.assertIn('historical pinned manifest 940e805f… matched', out.getvalue())
        with self.assertRaisesRegex(vuf.Refusal, 'not the expected export'):
            vuf.check(vuf.RELEASES / self.HISTORICAL, vuf.HISTORICAL_MANIFEST_SHA256['pd20-prototype-review'])

    def test_every_known_release_selects_its_own_pin(self):
        self.assertEqual(vuf.pinned_manifest(vuf.DEFAULT_RELEASE), ('active', vuf.EXPECTED_MANIFEST_SHA256))
        for name, pin in vuf.HISTORICAL_MANIFEST_SHA256.items():
            self.assertEqual(vuf.pinned_manifest(vuf.RELEASES / name), ('historical', pin))
        self.assertEqual(vuf.pinned_manifest(self.pkg.root), (None, None))

    def test_unknown_release_is_reported_unpinned(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(vuf.main(['--release', str(self.pkg.write())]), 0)
        self.assertIn('no pinned manifest for an unknown release', out.getvalue())

    def test_active_package_carries_the_accepted_boards_and_populations(self):
        manifest = json.loads((vuf.DEFAULT_RELEASE / 'manifest.json').read_text())
        boards = {r['board']: r for r in manifest['boards']}
        p, b = boards['board-p'], boards['board-b20-draft']
        self.assertEqual(p['source_hashes']['boards/board-p/board-p.kicad_pcb'],
                         '3cc1affe9901063b3f6a02d5628bd18698304ada89d8e5bfffde3ff600e5782f')
        self.assertEqual(b['source_hashes']['boards/board-b20-draft/board-b20-draft.kicad_pcb'],
                         '03ca5a249de03a7e755951bcb5a45742dab201d00ddd0205a1d9d620ed2e7da5')
        self.assertEqual((p['fitted_components'], p['bom_lines'], p['assembly_sides'], p['copper_layers']),
                         (44, 27, {'Top': 22, 'Bottom': 22}, ['F.Cu', 'B.Cu']))
        self.assertEqual((b['fitted_components'], b['bom_lines'], b['assembly_sides'], b['copper_layers']),
                         (294, 88, {'Top': 294}, ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu']))
        self.assertIn('mechanical/selected-support/boards/board-b20-draft/cooling/mechanical.json', manifest['artifact_hashes'])
        self.assertFalse(any(k.startswith('mechanical/supports/') for k in manifest['artifact_hashes']))

if __name__ == '__main__':
    unittest.main()
