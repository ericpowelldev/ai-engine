"""Tests of the file patterns of activities and of the script `predict` that prints the activities a folder's files match."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path


from baseline.features.modules.module_code import import_module_file
# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[4]
CODE_FOLDER = MODULE_FOLDER / "features" / "activities"

file_patterns = import_module_file(CODE_FOLDER / "activity_patterns.py")
predict = import_module_file(CODE_FOLDER / "scripts" / "predict.py")

# CORE - TESTS ---------------------------------------------------------------- #


class FilePatternsTest(unittest.TestCase):
    def test_the_walk_skips_folders_that_start_with_a_dot_and_stops_at_its_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            for path in ("b.md", "a/c.md", ".hidden/d.md"):
                (folder / path).parent.mkdir(parents=True, exist_ok=True)
                (folder / path).write_text("x", encoding="utf-8")
            self.assertEqual(file_patterns.folder_files(folder), ["b.md", "a/c.md"])
            self.assertEqual(len(file_patterns.folder_files(folder, limit=1)), 1)


class PredictTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.folder = self.root / "seed-bank"
        (self.folder / "trays").mkdir(parents=True)
        (self.folder / "trays" / "one.md").write_text("x", encoding="utf-8")

    def printed(self, patterns_text: str) -> str:
        """Run the script on the folder with a patterns file of the given text, giving what it prints."""
        patterns = self.root / "patterns.json"
        patterns.write_text(patterns_text, encoding="utf-8")
        output = io.StringIO()
        previous = os.getcwd()
        os.chdir(self.folder)
        try:
            with contextlib.redirect_stdout(output):
                self.assertEqual(predict.main([str(patterns)]), 0)
        finally:
            os.chdir(previous)
        return output.getvalue()

    def test_a_matching_activity_is_printed_after_the_lead_line_and_one_that_matches_nothing_is_left_out(self) -> None:
        text = self.printed(json.dumps({"patterns": {"germination": ["trays/*.md"], "pricing": ["*.xlsx"]}}))
        self.assertEqual(text.splitlines(), [predict.LEAD_LINE, "", "- germination: matches trays/one.md"])

    def test_nothing_is_printed_when_nothing_matches_or_the_patterns_file_is_not_in_its_form(self) -> None:
        for patterns_text in (json.dumps({"patterns": {"pricing": ["*.xlsx"]}}), "not json", json.dumps({"patterns": ["trays/*.md"]})):
            with self.subTest(patterns_text=patterns_text):
                self.assertEqual(self.printed(patterns_text), "")


if __name__ == "__main__":
    unittest.main()
