"""Tests of the options table script on a temporary module: the table written and then current, a check that writes nothing, and the refusals."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from lib.files.python_file import load_python_file
from lib.options.options_table import END_LINE, START_LINE, render_options_table

MODULE_FOLDER = Path(__file__).resolve().parents[3]
TABLE_FOLDER = MODULE_FOLDER / "utils" / "options_table"

options_table = load_python_file(TABLE_FOLDER / "options_table.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

OPTIONS = {"limit": 3, "rounding": {"up": True}}
STALE_README = f"# bakery\n\n## Options\n\n{START_LINE}\n\nThis module has no options.\n\n{END_LINE}\n\nThe end.\n"

# CORE - TESTS ---------------------------------------------------------------- #


class OptionsTableTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.module = Path(os.path.realpath(temporary.name)) / "bakery"
        write_json(self.module / "module.json", {"name": "bakery", "options": OPTIONS})
        self.readme = self.module / "README.md"
        self.readme.write_text(STALE_README, encoding="utf-8")

    def run_table(self, *extra: str):
        """Run the script's main on the module, giving its exit code and standard error."""
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            code = options_table.main([str(self.module), *extra])
        return code, error.getvalue()

    def test_a_check_of_a_stale_table_fails_and_writes_nothing(self) -> None:
        code, error = self.run_table("--check")
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertIn("not current", error)
        self.assertEqual(self.readme.read_text(encoding="utf-8"), STALE_README)

    def test_the_table_is_written_between_the_marker_lines_and_is_then_current(self) -> None:
        self.assertEqual(self.run_table(), (0, ""))
        text = self.readme.read_text(encoding="utf-8")
        self.assertIn(render_options_table(OPTIONS), text)
        self.assertTrue(text.startswith("# bakery\n") and text.endswith("The end.\n"))
        self.assertEqual(self.run_table("--check"), (0, ""))

    def test_a_readme_without_the_marker_lines_or_options_that_are_no_object_are_refused(self) -> None:
        self.readme.write_text("# bakery\n", encoding="utf-8")
        self.assertEqual(self.run_table()[0], USAGE_EXIT_CODE)
        self.readme.write_text(STALE_README, encoding="utf-8")
        write_json(self.module / "module.json", {"name": "bakery", "options": []})
        self.assertEqual(self.run_table()[0], USAGE_EXIT_CODE)
        self.assertEqual(self.readme.read_text(encoding="utf-8"), STALE_README)


if __name__ == "__main__":
    unittest.main()
