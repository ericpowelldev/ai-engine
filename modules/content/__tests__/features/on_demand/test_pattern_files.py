"""Tests of the pattern file: a file that is read back as it is rendered, and a bad file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

pattern_files = import_module_file(Path(__file__).resolve().parents[3] / "features" / "on_demand" / "pattern_files.py")

# CORE - PATTERN FILE TESTS ---------------------------------------------------------------- #


class PatternFileTest(unittest.TestCase):
    def test_a_pattern_file_reads_back_what_it_renders_and_a_bad_file_reads_as_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "guarded.json"
            path.write_text(pattern_files.render_patterns({"cataloguing": ("a/*.csv",)}), encoding="utf-8")
            self.assertEqual(pattern_files.read_patterns(path), {"cataloguing": ["a/*.csv"]})
            for text in (json.dumps({pattern_files.PATTERNS_KEY: ["a"]}), "{broken"):
                path.write_text(text, encoding="utf-8")
                self.assertEqual(pattern_files.read_patterns(path), {})


if __name__ == "__main__":
    unittest.main()
