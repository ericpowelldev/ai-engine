"""Tests of the script that prints a seed catalogue: its lines come out sorted, one variety per line."""

# IMPORTS ---------------------------------------------------------------- #

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = Path(__file__).resolve().parents[5] / "content" / "skills" / "seed-intake" / "scripts" / "list_catalogue.py"

# CORE - CATALOGUE SCRIPT ---------------------------------------------------------------- #


class ListScriptTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.folder = Path(self._temporary.name)

    def run_script(self, *arguments: str) -> subprocess.CompletedProcess:
        """Run list_catalogue.py with the arguments."""
        return subprocess.run([sys.executable, str(SCRIPT), *arguments], capture_output=True, text=True, timeout=30)

    def test_the_varieties_of_a_catalogue_come_out_sorted_one_per_line(self) -> None:
        catalogue = self.folder / "catalogue.csv"
        catalogue.write_text("sunflower\nbean\ntomato\nbean\n", encoding="utf-8")
        result = self.run_script(str(catalogue))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.split("\n")[:-1], ["bean", "bean", "sunflower", "tomato"])

    def test_a_missing_catalogue_fails_with_a_message(self) -> None:
        result = self.run_script(str(self.folder / "absent.csv"))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertNotEqual(result.stderr, "")

    def test_a_call_without_a_catalogue_fails(self) -> None:
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
