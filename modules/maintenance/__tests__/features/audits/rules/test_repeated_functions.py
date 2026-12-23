"""Tests of the audit `repeated_functions`: a repeated body is a finding whatever its docstring, its local names, and the names of its constants, and a different body or a small body is not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Dict

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

repeated_functions = import_module_file(RULES_FOLDER / "repeated_functions.py")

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

VALUE_AT = '''{constant} = {value}


def value_at(values, path):
    {local}{stated_type} = values.get(path)
    if {local} is None:
        return {constant}
    return {local}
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
            findings = repeated_functions.repeated_function_findings([folder / "first.py", folder / "second.py"], folder)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("first.py", 1), ("second.py", 1)])
        self.assertEqual(findings[0].message, "the function total has the same body as sum_up of second.py")

    def test_a_body_that_differs_in_the_names_of_its_constants_and_in_a_stated_type_is_found(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"first.py": VALUE_AT.format(constant="_MISSING", value="object()", local="found", stated_type=": Any"), "second.py": VALUE_AT.format(constant="NOT_SET", value="object()", local="value", stated_type="")})
            write_files(folder, {"other.py": VALUE_AT.format(constant="NOT_SET", value='"none"', local="found", stated_type="")})
            findings = repeated_functions.repeated_function_findings([folder / "first.py", folder / "second.py", folder / "other.py"], folder)
        self.assertEqual([finding.path for finding in findings], ["first.py", "second.py"])

    def test_two_bodies_that_use_their_locals_in_another_order_differ(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"a.py": "def less(a, b, c):\n    return (a - b) * (a - c) + a\n", "b.py": "def less(a, b, c):\n    return (b - a) * (a - c) + a\n"})
            self.assertEqual(repeated_functions.repeated_function_findings([folder / "a.py", folder / "b.py"], folder), [])

    def test_a_twin_in_the_same_file_is_found(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"twice.py": FIRST + "\n\n" + SECOND})
            findings = repeated_functions.repeated_function_findings([folder / "twice.py"], folder)
        self.assertEqual([finding.message for finding in findings], ["the function total has the same body as sum_up of twice.py", "the function sum_up has the same body as total of twice.py"])

    def test_a_different_body_and_a_small_body_are_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"different.py": DIFFERENT, "small_a.py": SMALL, "small_b.py": SMALL, "first.py": FIRST})
            findings = repeated_functions.repeated_function_findings([folder / name for name in ("different.py", "small_a.py", "small_b.py", "first.py")], folder)
        self.assertEqual([finding.path for finding in findings], [])

    def test_a_function_of_the_files_is_compared_with_the_others_shown_after_the_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "module"
            other_folder = Path(temporary) / "engine"
            folder.mkdir()
            other_folder.mkdir()
            write_files(folder, {"first.py": FIRST})
            write_files(other_folder, {"second.py": SECOND})
            findings = repeated_functions.repeated_function_findings([folder / "first.py"], folder, [other_folder / "second.py"], other_folder, "engine:")
        self.assertEqual([finding.message for finding in findings], ["the function total has the same body as sum_up of engine:second.py"])

    def test_a_file_that_cannot_be_parsed_is_left_out(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_files(folder, {"broken.py": "def (:\n", "first.py": FIRST})
            self.assertEqual(repeated_functions.repeated_function_findings([folder / "broken.py", folder / "first.py", folder / "missing.py"], folder), [])


if __name__ == "__main__":
    unittest.main()
