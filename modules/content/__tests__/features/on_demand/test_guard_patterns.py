"""Tests of guard_patterns.py: the guard's check of which skills are missing, and the pattern file."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file
from lib.patterns.pattern_files import read_patterns, render_patterns

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
CODE_FOLDER = MODULE_FOLDER / "features" / "on_demand"

guard_patterns = import_module_file(CODE_FOLDER / "guard_patterns.py")

# CORE - TESTS ---------------------------------------------------------------- #


class GuardCheckTest(unittest.TestCase):
    def test_a_skill_is_missing_when_a_pattern_matches_and_the_log_does_not_list_it(self) -> None:
        found = {"cataloguing": ["catalogue/**/*.csv"], "pricing": ["**/prices.csv"], "notes": ["*.md"]}
        self.assertEqual(guard_patterns.missing_skills(found, ["pricing"], "catalogue/old/prices.csv", False), ["cataloguing"])
        self.assertEqual(guard_patterns.missing_skills(found, [], "catalogue/a.md", False), [])
        self.assertEqual(guard_patterns.missing_skills(found, [], "CATALOGUE/a.csv", True), ["cataloguing"])

    def test_a_pattern_file_reads_back_what_it_renders_and_a_bad_file_reads_as_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "guarded.json"
            path.write_text(render_patterns({"cataloguing": ("a/*.csv",)}), encoding="utf-8")
            self.assertEqual(read_patterns(path), {"cataloguing": ["a/*.csv"]})
            path.write_text(json.dumps({"patterns": ["a"]}), encoding="utf-8")
            self.assertEqual(read_patterns(path), {})


if __name__ == "__main__":
    unittest.main()
