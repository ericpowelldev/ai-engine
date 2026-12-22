"""Tests of the script `options-table` on a temporary module: the table of its options and features written, and the refusals."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.modules.module_code import import_module_file
from lib.options.options_table import END_LINE, START_LINE, render_options_table

MODULE_FOLDER = Path(__file__).resolve().parents[4]
SCRIPTS_FOLDER = MODULE_FOLDER / "features" / "engine_audit" / "scripts"

options_table = import_module_file(SCRIPTS_FOLDER / "options_table.py")
declared = import_module_file(MODULE_FOLDER / "features" / "audits" / "declared.py")

# CONSTANTS ---------------------------------------------------------------- #

OPTIONS = {"limit": 3, "rounding": {"up": True}}
FEATURES = {"glazes": False}
STALE_README = f"# bakery\n\n## Options\n\n{START_LINE}\n\nThis module has no options.\n\n{END_LINE}\n\nThe end.\n"

# CORE - TESTS ---------------------------------------------------------------- #


class OptionsTableTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.module = Path(os.path.realpath(temporary.name)) / "bakery"
        write_json(self.module / "module.json", {"name": "bakery", "options": OPTIONS, "features": FEATURES})
        self.readme = self.module / "README.md"
        self.readme.write_text(STALE_README, encoding="utf-8")

    def run_table(self, *extra: str):
        """Run the script's main on the module, giving its exit code and standard error."""
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            code = options_table.main([str(self.module), *extra])
        return code, error.getvalue()

    def test_the_table_of_options_and_features_is_written_between_the_marker_lines(self) -> None:
        self.assertEqual(self.run_table(), (0, ""))
        text = self.readme.read_text(encoding="utf-8")
        self.assertIn(render_options_table(declared.table_options({"options": OPTIONS, "features": FEATURES})), text)
        self.assertTrue(text.startswith("# bakery\n") and text.endswith("The end.\n"))
        self.assertEqual(self.run_table("--check"), (0, ""))

    def test_a_check_of_a_stale_table_fails_and_writes_nothing(self) -> None:
        code, error = self.run_table("--check")
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertIn("not current", error)
        self.assertEqual(self.readme.read_text(encoding="utf-8"), STALE_README)

    def test_a_readme_without_the_marker_lines_or_options_that_are_no_object_are_refused(self) -> None:
        self.readme.write_text("# bakery\n", encoding="utf-8")
        self.assertEqual(self.run_table()[0], USAGE_EXIT_CODE)
        self.readme.write_text(STALE_README, encoding="utf-8")
        write_json(self.module / "module.json", {"name": "bakery", "options": []})
        self.assertEqual(self.run_table()[0], USAGE_EXIT_CODE)
        self.assertEqual(self.readme.read_text(encoding="utf-8"), STALE_README)


if __name__ == "__main__":
    unittest.main()
