"""Tests of the audit `system_checks`: each way to ask for the operating system, and what only looks like one."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

system_checks = import_module_file(RULES_FOLDER / "system_checks.py")

# CORE - TESTS ---------------------------------------------------------------- #


class SystemChecksTest(unittest.TestCase):
    def lines(self, text: str) -> List[int]:
        """Give the lines of the findings on one file of code."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "oven.py"
            path.write_text(text, encoding="utf-8")
            return [finding.line for finding in system_checks.system_check_findings([path], Path(folder))]

    def test_each_way_to_ask_is_found(self) -> None:
        self.assertEqual(self.lines("import os\nimport sys as system\nfrom os import name\nfrom sys import platform as here\nHOT = os.name == 'nt'\nCOLD = system.platform\n"), [3, 4, 5, 6])
        self.assertEqual(self.lines("import os\nimport platform as machine\nimport sys\nfrom platform import system\nHOT = machine.system()\nWARM = os.uname()\nCOLD = sys.getwindowsversion()\n"), [4, 5, 6, 7])

    def test_other_names_of_the_same_words_and_a_file_that_is_no_python_are_left_alone(self) -> None:
        self.assertEqual(self.lines("import os\nimport platform\nimport sys\nPARTS = (os.sep, platform.machine(), sys.version, tray.name, tray.platform, tray.system())\nfrom .sys import platform\n"), [])
        self.assertEqual(self.lines("def (:\n"), [])


if __name__ == "__main__":
    unittest.main()
