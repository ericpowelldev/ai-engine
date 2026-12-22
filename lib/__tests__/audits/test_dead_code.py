"""Tests of the audit `dead_code`: a function that no other line names is a finding, and the code of the uses counts as naming."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from lib.audits.dead_code import dead_code_findings

# CONSTANTS ---------------------------------------------------------------- #

DEFINITIONS = "def called():\n    return 1\n\n\ndef never_called():\n    return 0\n\n\ndef used_elsewhere():\n    return 2\n\n\nclass Case:\n    def test_it(self):\n        called()\n"
OTHER = "from definitions import used_elsewhere\n\nused_elsewhere()\n"
SHELL = "#!/usr/bin/env bash\nhelper() {\n  echo x\n}\n"

LIBRARY_CALLED = """import ast
from html.parser import HTMLParser


class Reader(HTMLParser):
    def handle_data(self, data):
        pass

    def never_called(self):
        pass


class Walker(ast.NodeTransformer):
    def visit_Name(self, node):
        return node


class Own:
    def visit_Name(self, node):
        return node


Reader(), Walker(), Own()
"""

# CORE - TESTS ---------------------------------------------------------------- #


class DeadCodeTest(unittest.TestCase):
    def write(self, folder: Path, name: str, text: str) -> Path:
        """Write a file into a folder and give its path."""
        path = folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_only_the_function_that_nothing_names_is_found_and_a_use_in_other_code_counts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            definitions, other = self.write(folder, "definitions.py", DEFINITIONS), self.write(folder, "other.py", OTHER)
            alone = dead_code_findings([definitions], [], folder)
            with_uses = dead_code_findings([definitions], [other], folder)
        self.assertEqual({finding.message for finding in alone}, {"no other line names the function never_called", "no other line names the function used_elsewhere"})
        self.assertEqual([finding.message for finding in with_uses], ["no other line names the function never_called"])

    def test_a_definition_in_a_file_outside_the_files_is_never_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            definitions = self.write(folder, "definitions.py", DEFINITIONS)
            self.assertEqual(dead_code_findings([], [definitions], folder), [])

    def test_a_shell_function_is_a_definition_too(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            findings = dead_code_findings([self.write(folder, "run.sh", SHELL)], [], folder)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("run.sh", 2)])

    def test_a_method_that_the_standard_library_calls_is_no_finding(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            findings = dead_code_findings([self.write(folder, "parts.py", LIBRARY_CALLED)], [], folder)
        self.assertEqual(sorted(finding.message for finding in findings), ["no other line names the function never_called", "no other line names the function visit_Name"])


if __name__ == "__main__":
    unittest.main()
