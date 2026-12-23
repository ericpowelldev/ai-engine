"""Tests of the excerpts of code: what is shown of a long function, of a class, and of a file, and that each keeps its whole text beside it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

EVIDENCE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "evidence"

code_units = import_module_file(EVIDENCE_FOLDER / "code_units.py")
excerpts = import_module_file(EVIDENCE_FOLDER / "excerpts.py")

# CONSTANTS ---------------------------------------------------------------- #

CODE = '''"""Boil jam.

Run it with a pot.
"""

SUGAR = "white"
SALT = "none"


class Pot:
    size: int = 3

    def boil(
        self,
        fruits,
    ):
        """Boil the fruits."""
        heat = self.size
        self.stir(SALT)
        for fruit in fruits:
            if fruit.is_red:
                fruit.cook()
            else:
                raise ValueError(f"{fruit} needs {SUGAR} and {heat}")
        try:
            self.pour()
        except OSError:
            self.wipe()
        return fruits

    def stir(self, spoon):
        return spoon
'''

# CORE - TESTS ---------------------------------------------------------------- #


class ExcerptsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "pot.py"
            path.write_text(CODE, encoding="utf-8")
            cls.file = code_units.CodeFile(path, "pot.py")
        cls.boil = cls.unit("Pot.boil")

    @classmethod
    def unit(cls, name: str) -> code_units.CodeUnit:
        """Give a function of the file by its name."""
        return next(unit for unit in cls.file.units if unit.name == name)

    def hits(self, kind: type) -> list:
        """Give the nodes of one kind in the long function."""
        return [node for node in ast.walk(self.boil.node) if isinstance(node, kind)]

    def test_a_long_function_shows_the_hit_with_its_conditions_and_what_its_names_hold(self) -> None:
        place = excerpts.excerpt(self.boil, self.hits(ast.Raise), whole_chars=0)
        for line in ('SUGAR = "white"', "class Pot:", "        fruits,", '"""Boil the fruits."""', "heat = self.size", "for fruit in fruits:", "if fruit.is_red:", "else:", "raise ValueError", code_units.GAP_MARK):
            self.assertIn(line, place.text)
        for line in ("SALT", "fruit.cook()", "self.pour()", "return fruits"):
            self.assertNotIn(line, place.text)
        self.assertEqual(place.whole, self.boil.place.text)
        self.assertEqual((place.first_line, place.last_line), (self.boil.first_line, self.boil.last_line))
        self.assertNotIn("heat = self.size", excerpts.excerpt(self.boil, self.hits(ast.Raise), with_bindings=False, whole_chars=0).text)

    def test_a_hit_in_a_handler_shows_the_line_that_catches(self) -> None:
        text = excerpts.excerpt(self.boil, self.hits(ast.ExceptHandler)[0].body, whole_chars=0).text
        self.assertIn("        try:\n", text)
        self.assertIn("        except OSError:\n            self.wipe()\n", text)
        self.assertNotIn("self.pour()", text)

    def test_a_short_function_is_shown_whole(self) -> None:
        self.assertEqual(excerpts.excerpt(self.boil, whole_chars=len(self.boil.place.text)), self.boil.place)

    def test_a_class_is_shown_without_the_bodies_of_its_methods(self) -> None:
        node = next(node for node in self.file.tree.body if isinstance(node, ast.ClassDef))
        place = excerpts.outline(self.file, node)
        for line in ("class Pot:", "size: int = 3", '"""Boil the fruits."""', "def stir(self, spoon):"):
            self.assertIn(line, place.text)
        self.assertNotIn("return", place.text)
        self.assertIn("return spoon", place.whole)
        self.assertIn('SUGAR = "white"', excerpts.outline(self.file).text)

    def test_a_file_is_shown_by_the_opening_of_its_description_and_a_function_by_one_line(self) -> None:
        self.assertIn("Boil jam.", excerpts.file_excerpt(self.file).text)
        self.assertNotIn("Run it", excerpts.file_excerpt(self.file).text)
        self.assertEqual(excerpts.signature(self.boil).text, "Pot.boil(fruits): Boil the fruits.")


if __name__ == "__main__":
    unittest.main()
