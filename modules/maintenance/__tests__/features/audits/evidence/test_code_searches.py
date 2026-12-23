"""Tests of the searches of an index of code: the units with what they read, the functions that write, build a path from a project, report a problem, meet a failure, or keep an older form, and the tests that assert weakly."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from typing import Dict, Iterable, List

from baseline.features.modules.module_code import import_module_file

EVIDENCE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "evidence"

code_searches = import_module_file(EVIDENCE_FOLDER / "code_searches.py")
index_case = import_module_file(Path(__file__).resolve().parent / "index_case.py")

# CONSTANTS ---------------------------------------------------------------- #


LIDS_CODE = """
def report(issues, message):
    issues.add("jam", message)


def pass_on(issues):
    report(issues, "the lid is loose")


def lid_state(jar):
    return "the jar has no lid" if jar else ""


def check(context, jar):
    text = lid_state(jar)
    context.issues.add("jam", text)


def look(name):
    return None, f"names the jar {name}, which no shelf has"


def forward(value):
    problem = look(value)
    return problem


def add_row(rows):
    rows.add("the lid is fine")


def say(text):
    print(f"jam: {text}", file=sys.stderr)


def open_jar(jar):
    say(f"the jar {jar} opens")


def refuse(jar):
    raise ValueError("a jar of glass")
"""

# CORE - UNITS ---------------------------------------------------------------- #


class CodeUnitsTest(unittest.TestCase):
    def test_a_function_comes_with_the_constants_and_the_class_line_that_it_reads(self) -> None:
        text = 'LID = "red"\nBOX = "blue"\n\n\nclass Jar:\n    size: int = 3\n    depth: int = 4\n\n    @property\n    def label(self):\n        return LID * self.size\n'
        unit = next(unit for unit in index_case.index_of(self, {"jar.py": text}).units if unit.name == "Jar.label")
        shown = unit.place.text
        for line in ('LID = "red"', "class Jar:", "size: int = 3", "@property", "return LID * self.size"):
            self.assertIn(line, shown)
        self.assertNotIn("BOX", shown)
        self.assertNotIn("depth", shown)
        self.assertEqual((unit.place.first_line, unit.place.last_line), (9, 11))

    def test_a_call_is_followed_through_imports_and_the_own_class_and_never_to_a_method_of_plain_values(self) -> None:
        user = "import a\nfrom a import fill as pour\n\n\nclass Shelf:\n    def get(self):\n        pass\n\n    def use(self, row):\n        pour(row)\n        a.fill(row)\n        self.get()\n        row.get()\n"
        index = index_case.index_of(self, {"a.py": "def fill(jar):\n    pass\n", "b.py": user})
        unit = next(unit for unit in index.units if unit.name == "Shelf.use")
        calls = [node.value.func for node in unit.node.body if isinstance(node, ast.Expr)]
        self.assertEqual([index_case.names(index.reached_by(unit, called)) for called in calls], [["fill"], ["fill"], ["Shelf.get"], []])


# CORE - PROBLEMS ---------------------------------------------------------------- #


class ProblemSearchesTest(unittest.TestCase):
    def test_an_issue_is_found_where_it_is_added_printed_or_raised_and_where_its_text_is_made(self) -> None:
        found = index_case.names(code_searches.issue_units(index_case.index_of(self, {"lids.py": LIDS_CODE})))
        self.assertEqual(found, ["report", "pass_on", "lid_state", "check", "look", "say", "open_jar", "refuse"])

    def test_a_failure_is_a_catch_a_raise_an_exit_or_a_suppressed_error(self) -> None:
        text = "import sys\n\n\ndef a():\n    try:\n        pass\n    except OSError:\n        pass\n\n\ndef b():\n    raise ValueError\n\n\ndef c():\n    sys.exit(2)\n\n\ndef d():\n    with suppress(OSError):\n        pass\n\n\ndef e():\n    return 1\n"
        self.assertEqual(index_case.names(unit for unit in index_case.index_of(self, {"f.py": text}).units if code_searches.failure_nodes(unit)), ["a", "b", "c", "d"])

    def test_a_limit_is_a_cut_a_length_held_to_a_size_or_the_name_of_a_cap(self) -> None:
        text = "def a(rows):\n    return rows[:SHOWN]\n\n\ndef b(rows):\n    if len(rows) > 9:\n        raise ValueError\n\n\ndef c(text, soft_cap):\n    return text if text < soft_cap else ''\n\n\ndef d(rows):\n    return max(rows[1:]) if len(rows) > 0 else rows[:-1]\n\n\ndef e(rows, place):\n    return place < len(rows)\n"
        self.assertEqual(index_case.names(unit for unit in index_case.index_of(self, {"f.py": text}).units if code_searches.limit_nodes(unit)), ["a", "b", "c"])

    def test_second_names_wrappers_double_lookups_and_words_of_an_older_form_are_found(self) -> None:
        text = 'from jam import boil as cook\n\nstir = cook\nSIZE = 3\n\n\ndef heat(pot, minutes):\n    """Heat."""\n    return cook(pot, minutes)\n\n\ndef size(row):\n    return row.get("size", row.get("width"))\n\n\ndef lid(row):\n    # The key was renamed, and this one is legacy.\n    return row\n\n\ndef plain(pot, minutes):\n    return cook(minutes, pot)\n'
        groups = [places for file in index_case.index_of(self, {"p.py": text}).files.values() for places in code_searches.older_form_places(file)]
        self.assertEqual([place.first_line for place in groups[0]], [1, 3])
        self.assertEqual([places[0].first_line for places in groups[1:]], [7, 12, 16])

    def test_a_test_is_weak_when_it_and_its_helpers_only_assert_that_something_is_there(self) -> None:
        text = "class JarTest:\n    def check(self, jar):\n        self.assertEqual(jar, 1)\n\n    def test_strong(self):\n        self.check(1)\n\n    def test_weak(self):\n        self.assertTrue(fill())\n\n    def test_none(self):\n        fill()\n\n\ndef fill():\n    return 1\n"
        found = {unit.short_name: (is_weak, len(places)) for unit, is_weak, places in code_searches.test_places(index_case.index_of(self, {"__tests__/test_jar.py": text}), len(text))}
        self.assertEqual(found, {"test_strong": (False, 2), "test_weak": (True, 2), "test_none": (True, 2)})

    def test_a_name_is_found_as_a_text_and_through_the_constant_that_holds_it(self) -> None:
        reader = "from names import LID_OPTION\n\n\ndef a(options):\n    return options[LID_OPTION]\n\n\ndef b(options):\n    return options['lid']\n\n\ndef c(options):\n    return options['box']\n"
        index = index_case.index_of(self, {"names.py": 'LID_OPTION = "lid"\n', "a.py": reader})
        found = index_case.names(unit for unit in code_searches.units_naming(index.units, "lid", code_searches.constants_worth(index, "lid")) if unit.is_function)
        self.assertEqual(found, ["a", "b"])


if __name__ == "__main__":
    unittest.main()
