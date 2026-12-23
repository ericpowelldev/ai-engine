"""Tests of the status script for the brand claude: it prints the number of variety documents of the module."""

# IMPORTS ---------------------------------------------------------------- #

import subprocess
import sys
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
SCRIPT = MODULE_FOLDER / "features" / "status" / "wiring" / "claude" / "status.py"
VARIETIES_FOLDER = MODULE_FOLDER / "content" / "varieties"
TIMEOUT_SECONDS = 30

# CORE - STATUS SCRIPT ---------------------------------------------------------------- #


class StatusScriptTest(unittest.TestCase):
    def test_the_line_counts_the_modules_variety_documents(self) -> None:
        result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.split()[0], str(len(list(VARIETIES_FOLDER.glob("*.md")))))


if __name__ == "__main__":
    unittest.main()
