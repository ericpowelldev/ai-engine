"""Tests of pieces.py: the guard's check of which pieces are missing, and the pieces file."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path

from lib.files.python_file import load_python_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "loading"

pieces = load_python_file(UTILS_FOLDER / "pieces.py", once=True)

# CORE - TESTS ---------------------------------------------------------------- #


class GuardCheckTest(unittest.TestCase):
    def test_a_piece_is_missing_when_a_pattern_matches_and_the_log_does_not_list_it(self) -> None:
        found = {"cataloguing": ["catalogue/**/*.csv"], "pricing": ["**/prices.csv"], "notes": ["*.md"]}
        self.assertEqual(pieces.missing_pieces(found, ["pricing"], "catalogue/old/prices.csv", False), ["cataloguing"])
        self.assertEqual(pieces.missing_pieces(found, [], "catalogue/a.md", False), [])
        self.assertEqual(pieces.missing_pieces(found, [], "CATALOGUE/a.csv", True), ["cataloguing"])

    def test_the_pieces_file_reads_back_what_it_renders_and_a_bad_file_reads_as_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "pieces.json"
            path.write_text(pieces.render_pieces([("cataloguing", ("a/*.csv",))]), encoding="utf-8")
            self.assertEqual(pieces.read_pieces(path), {"cataloguing": ["a/*.csv"]})
            path.write_text(json.dumps({"pieces": ["a"]}), encoding="utf-8")
            self.assertEqual(pieces.read_pieces(path), {})


if __name__ == "__main__":
    unittest.main()
