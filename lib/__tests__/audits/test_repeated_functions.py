"""Tests of the audit `repeated_functions`: a body repeated in another file is a finding whatever its docstring and local names, and a different body, a small body, or a twin in the same file is not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Dict

from lib.audits.repeated_functions import repeated_function_findings

# CONSTANTS ---------------------------------------------------------------- #

FIRST = '''def total(rows):
    """Add the rows."""
    result = 0
    for row in rows:
        if row > 0:
            result = result + row * 2
    return result
'''

SECOND = '''def sum_up(items):
    """Another docstring."""
    acc = 0
    for item in items:
        if item > 0:
            acc = acc + item * 2
    return acc
'''

DIFFERENT = '''def total(rows):
    result = 0
    for row in rows:
        if row > 0:
            result = result + row * 3
    return result
'''

SMALL = "def one():\n    return 1\n"

# HELPERS ---------------------------------------------------------------- #


def write_files(folder: Path, texts: Dict[str, str]) -> None:
    """Write each text under its relative name."""
    for name, text in texts.items():
        (folder / name).write_text(text, encoding="utf-8")


# CORE - TESTS ---------------------------------------------------------------- #


class RepeatedFunctionsTest(unittest.TestCase):
    def test_a_body_repeated_in_another_file_is_found_in_both_whatever_its_docstring_and_local_names(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"first.py": FIRST, "second.py": SECOND})
            findings = repeated_function_findings([folder / "first.py", folder / "second.py"], folder)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("first.py", 1), ("second.py", 1)])
        self.assertEqual(findings[0].message, "the function total has the same body as second.py:1")

    def test_a_different_body_a_small_body_and_a_twin_in_the_same_file_are_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"different.py": DIFFERENT, "small_a.py": SMALL, "small_b.py": SMALL, "twice.py": FIRST + "\n\n" + SECOND})
            findings = repeated_function_findings([folder / name for name in ("different.py", "small_a.py", "small_b.py", "twice.py")], folder)
        self.assertEqual([finding.path for finding in findings], [])

    def test_a_function_of_the_files_is_compared_with_the_others_shown_after_the_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "module"
            other_folder = Path(temporary) / "engine"
            folder.mkdir()
            other_folder.mkdir()
            write_files(folder, {"first.py": FIRST})
            write_files(other_folder, {"second.py": SECOND})
            findings = repeated_function_findings([folder / "first.py"], folder, [other_folder / "second.py"], other_folder, "engine:")
        self.assertEqual([finding.message for finding in findings], ["the function total has the same body as engine:second.py:1"])

    def test_a_file_that_cannot_be_parsed_is_left_out(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"broken.py": "def (:\n", "first.py": FIRST})
            self.assertEqual(repeated_function_findings([folder / "broken.py", folder / "first.py", folder / "missing.py"], folder), [])


if __name__ == "__main__":
    unittest.main()
