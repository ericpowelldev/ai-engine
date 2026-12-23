"""Tests of the audit `code_form`: each fault of form in a Python or shell file is a finding."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

code_form = import_module_file(RULES_FOLDER / "code_form.py")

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
SEPARATOR = "# {} " + "-" * code_form.SEPARATOR_DASHES + " #"

# CORE - TESTS ---------------------------------------------------------------- #


class CodeFormTest(unittest.TestCase):
    def test_each_fault_is_found_and_a_tidy_file_has_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            untidy, shell, tidy = folder / "untidy.py", folder / "untidy.sh", folder / "tidy.py"
            untidy.write_text(UNTIDY_PYTHON, encoding="utf-8")
            shell.write_text("#!/usr/bin/env bash\necho untidy\n", encoding="utf-8")
            tidy.write_text(TIDY_PYTHON, encoding="utf-8")
            findings = code_form.code_form_findings([untidy, shell, tidy], folder)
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

    def test_a_section_core_without_a_name_is_found_in_python_and_in_shell(self) -> None:
        core, named = SEPARATOR.format("CORE"), SEPARATOR.format("CORE - BAKING")
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "bare.py").write_text(f'"""Bare."""\n\n{named}\n\n{core}\n', encoding="utf-8")
            (folder / "bare.sh").write_text(f"#!/usr/bin/env bash\n# Bare.\n\n{core}\n", encoding="utf-8")
            (folder / "named.py").write_text(f'"""Named."""\n\n{named}\n\nQUOTED = """\n{core}\n"""\n', encoding="utf-8")
            findings = code_form.code_form_findings([folder / name for name in ("bare.py", "bare.sh", "named.py")], folder)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("bare.py", 5), ("bare.sh", 4)])
        self.assertEqual({finding.message for finding in findings}, {"the section CORE has no name"})


if __name__ == "__main__":
    unittest.main()
