"""Tests of the audit `code_form`: each fault of form in a Python or shell file is a finding."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from lib.audits.code_form import code_form_findings

# CONSTANTS ---------------------------------------------------------------- #

UNTIDY_PYTHON = '''import sys

# CONSTANTS ---------------------------------------------------------------- #

LIMIT = 1

# IMPORTS ---------------------------------------------------------------- #

# CORE ---------- #


def called():
    return LIMIT


def never_called():
    """A docstring
    over two lines."""
    return 0
'''
TIDY_PYTHON = '''"""A tidy file."""

# ARGUMENTS ---------------------------------------------------------------- #

NAME = "one"

# CONSTANTS ---------------------------------------------------------------- #

LIMIT = 1

# CORE - ON-DEMAND ONE ---------------------------------------------------------------- #

QUOTED = """
# CORE ---------- #
# IMPORTS ---------------------------------------------------------------- #
"""


def one() -> int:
    """Give one."""
    return 1
'''

# CORE - TESTS ---------------------------------------------------------------- #


class CodeFormTest(unittest.TestCase):
    def test_each_fault_is_found_and_a_tidy_file_has_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            untidy, shell, tidy = folder / "untidy.py", folder / "untidy.sh", folder / "tidy.py"
            untidy.write_text(UNTIDY_PYTHON, encoding="utf-8")
            shell.write_text("#!/usr/bin/env bash\necho untidy\n", encoding="utf-8")
            tidy.write_text(TIDY_PYTHON, encoding="utf-8")
            findings = code_form_findings([untidy, shell, tidy], folder)
        by_path = {}
        for finding in findings:
            by_path.setdefault(finding.path, []).append(finding.message)
        self.assertEqual(
            by_path["untidy.py"],
            [
                "the file does not open with a description",
                "the section IMPORTS is out of order",
                "a section separator is not in the standard form",
                "the function called has no docstring",
                "the docstring of never_called spans more than one line",
            ],
        )
        self.assertEqual(by_path["untidy.sh"], ["the file does not open with a description", "the file has no section separator"])
        self.assertNotIn("tidy.py", by_path)


if __name__ == "__main__":
    unittest.main()
