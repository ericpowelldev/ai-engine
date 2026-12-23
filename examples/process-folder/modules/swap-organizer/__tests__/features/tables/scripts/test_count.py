"""Tests of the script `count.py`: it prints the number of tables of a tables file, and fails on a file that lists none."""

# IMPORTS ---------------------------------------------------------------- #

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = Path(__file__).resolve().parents[4] / "features" / "tables" / "scripts" / "count.py"
TIMEOUT_SECONDS = 30

# CORE - COUNT SCRIPT ---------------------------------------------------------------- #


class CountScriptTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tables_file = Path(temporary.name) / "tables.json"

    def run_script(self, *arguments: str) -> subprocess.CompletedProcess:
        """Run count.py with the arguments."""
        return subprocess.run([sys.executable, str(SCRIPT), *arguments], capture_output=True, text=True, timeout=TIMEOUT_SECONDS)

    def test_the_tables_of_the_file_are_counted(self) -> None:
        self.tables_file.write_text(json.dumps({"tables": ["beans", "herbs", "flowers"]}), encoding="utf-8")
        result = self.run_script(str(self.tables_file))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.split()[0], "3")

    def test_a_missing_file_a_file_with_no_list_and_a_call_without_a_file_fail(self) -> None:
        self.assertNotEqual(self.run_script(str(self.tables_file)).returncode, 0)
        for value in ({"stalls": ["beans"]}, {"tables": "beans"}):
            with self.subTest(value=value):
                self.tables_file.write_text(json.dumps(value), encoding="utf-8")
                result = self.run_script(str(self.tables_file))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertNotEqual(result.stderr, "")
        self.assertNotEqual(self.run_script().returncode, 0)


if __name__ == "__main__":
    unittest.main()
