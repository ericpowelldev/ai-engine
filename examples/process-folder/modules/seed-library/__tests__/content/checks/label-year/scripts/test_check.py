"""Tests of the check `label-year`: a label file's name needs a four-digit year, and an action with no file passes."""

# IMPORTS ---------------------------------------------------------------- #

import os
import subprocess
import sys
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = Path(__file__).resolve().parents[5] / "content" / "checks" / "label-year" / "scripts" / "check.py"
FILE_VARIABLE = "ENGINE_CHECK_FILE"

# CORE - LABEL YEAR CHECK ---------------------------------------------------------------- #


class LabelYearCheckTest(unittest.TestCase):
    def run_check(self, file_path: str) -> subprocess.CompletedProcess:
        """Run the check as the engine does, with the written file's path in its variable."""
        environment = {**os.environ, FILE_VARIABLE: file_path}
        return subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, timeout=30, env=environment)

    def test_a_name_with_a_year_passes(self) -> None:
        result = self.run_check("labels/tomato-2026.txt")
        self.assertEqual(result.returncode, 0)

    def test_a_name_without_a_year_is_a_finding_with_a_message(self) -> None:
        result = self.run_check("labels/tomato.txt")
        self.assertEqual(result.returncode, 2)
        self.assertIn("tomato.txt", result.stderr)

    def test_a_year_inside_a_longer_number_is_no_year(self) -> None:
        result = self.run_check("labels/tomato-20260.txt")
        self.assertEqual(result.returncode, 2)

    def test_an_action_with_no_file_passes(self) -> None:
        result = self.run_check("")
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
