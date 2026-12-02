"""Exercise the generator with a cap whose blind bore breaks through the base."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import generate


class CapGeometryTest(unittest.TestCase):
    def test_through_bore_rejected_at_both_spacer_heights(self):
        original_cut = generate.cq.Shape.cut

        def through_bore(column, cutter):
            # Extend the real aperture cutter below the floor while keeping the
            # original opening at the seat. The result remains one closed mesh.
            extended = cutter.fuse(cutter.translate((0, 0, -4.0)))
            return original_cut(column, extended)

        for height in (3.2, 2.4):
            with self.subTest(height=height), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                generate.generate(out, height)
                original = {p.name: p.read_bytes() for p in out.iterdir()}
                with patch.object(generate.cq.Shape, 'cut', through_bore):
                    with self.assertRaisesRegex(ValueError, r'retaining_cap\.solid_below_floor'):
                        generate.generate(Path(tmp), height)
                self.assertEqual(original, {p.name: p.read_bytes() for p in out.iterdir()})
