"""Tests of the file patterns of activities and of the script `predict` that prints the activities a folder's files match."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "activities"

# The script imports its sibling by name, as it does when it runs from its own folder. No bytecode is written into the module's folder.
sys.path.insert(0, str(UTILS_FOLDER))
_writes_bytecode = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import file_patterns  # noqa: E402
import predict  # noqa: E402

sys.dont_write_bytecode = _writes_bytecode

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
        with contextlib.redirect_stdout(output):
            self.assertEqual(predict.main([str(patterns), str(self.folder)]), 0)
        return output.getvalue()

    def test_a_matching_activity_is_printed_after_the_lead_line_and_one_that_matches_nothing_is_left_out(self) -> None:
        text = self.printed(json.dumps({"activities": {"germination": ["trays/*.md"], "pricing": ["*.xlsx"]}}))
        self.assertEqual(text.splitlines(), [predict.LEAD_LINE, "", "- germination: matches trays/one.md"])

    def test_nothing_is_printed_when_nothing_matches_or_the_patterns_file_is_not_in_its_form(self) -> None:
        for patterns_text in (json.dumps({"activities": {"pricing": ["*.xlsx"]}}), "not json", json.dumps({"activities": ["trays/*.md"]})):
            with self.subTest(patterns_text=patterns_text):
                self.assertEqual(self.printed(patterns_text), "")


if __name__ == "__main__":
    unittest.main()
