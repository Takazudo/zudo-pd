"""Regression checks for the artwork-only boundary to the November cooler CAD."""
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "silk_check", Path(__file__).with_name("verify-p-silkscreen.py")
)
silk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(silk)


class ArtworkBoundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = silk.PCB.read_text()
        cls.fab = json.loads((silk.NEW / "reference-policy.json").read_text())["fab"]
        cls.original = silk.tree(cls.source, "Cmts.User", cls.fab)

    def test_physical_changes_and_font_changes_survive_normalization(self):
        for old, new in (
            ("(at 18.15 13)", "(at 18.25 13)"),             # C3 placement
            ("(start 4.65 26.15)", "(start 4.7 26.15)"),  # copper trace
            ("(thickness 0.15)", "(thickness 0.12)"),      # first reference
        ):
            with self.subTest(old=old):
                self.assertIn(old, self.source)
                changed = self.source.replace(old, new, 1)
                self.assertTrue(silk.tree(changed, "Cmts.User", self.fab) != self.original)

    def test_reference_cannot_move_to_copper(self):
        start, rest = self.source.split('(property "Reference" "C3"', 1)
        changed = start + '(property "Reference" "C3"' + rest.replace('(layer "F.SilkS")', '(layer "F.Cu")', 1)
        with self.assertRaisesRegex(ValueError, "Unexpected reference layer: C3"):
            silk.tree(changed, "Cmts.User", self.fab)
