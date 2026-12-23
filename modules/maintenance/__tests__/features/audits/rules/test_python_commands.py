"""Tests of the audit `python_commands`: a bare `python` command is a finding unless the document names another way to start Python."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

python_commands = import_module_file(RULES_FOLDER / "python_commands.py")

# CORE - TESTS ---------------------------------------------------------------- #


class PythonCommandsTest(unittest.TestCase):
    def test_a_bare_command_is_found_unless_the_document_names_python3(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            bare, covered = folder / "bare.md", folder / "covered.md"
            bare.write_text("# Run\n\nStart it with `python run.py` now.\n", encoding="utf-8")
            covered.write_text("Start it with `python run.py`, or `python3 run.py` where python is missing.\n", encoding="utf-8")
            findings = python_commands.python_command_findings([bare, covered], folder)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("bare.md", 3)])


if __name__ == "__main__":
    unittest.main()
