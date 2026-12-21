"""Tests of the neutral wiring of checks: the choice of which checks run, and the declaration with its file patterns as regular expressions."""

# IMPORTS ---------------------------------------------------------------- #

import json
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from lib.patterns.file_patterns import pattern_expression

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]

# VARIABLES ---------------------------------------------------------------- #

DECLARATIONS = wiring_file(MODULE_FOLDER, "shared", "declarations")
CHECK_SELECTION = wiring_file(MODULE_FOLDER, "shared", "check_selection")

# CORE - TESTS ---------------------------------------------------------------- #


class DeclarationTest(unittest.TestCase):
    def test_the_declaration_carries_the_when_the_answer_the_script_the_expressions_and_the_time_limit(self) -> None:
        fields = {"when": "before_write", "on_finding": "warns", "script": "/checks/label-year/check.py", "filetypes": ["labels/**/*.txt"], "rule": "labels-need-a-year"}
        declaration = json.loads(DECLARATIONS.declaration_text("label-year", fields, 7))
        self.assertEqual(
            declaration,
            {
                "name": "label-year",
                "when": "before_write",
                "on_finding": "warns",
                "script": fields["script"],
                "patterns": [pattern_expression("labels/**/*.txt").pattern],
                "timeout_seconds": 7,
            },
        )
        self.assertEqual(json.loads(DECLARATIONS.declaration_text("tidy-desk", {**fields, "filetypes": []}, 7))["patterns"], [])
        self.assertTrue(DECLARATIONS.declaration_path("label-year").endswith("label-year.json"))


class CheckSelectionTest(unittest.TestCase):
    def test_each_decides_by_the_name_and_the_enabled_field_decides_otherwise(self) -> None:
        each = {"label-year": True, "label-size": False, "tray-count": "no"}
        found = {
            name: CHECK_SELECTION.is_enabled(name, fields, each)
            for name, fields in (("label-year", {"enabled": False}), ("label-size", {}), ("tray-count", {}), ("seed-dates", {"enabled": False}))
        }
        self.assertEqual(found, {"label-year": True, "label-size": False, "tray-count": True, "seed-dates": False})

    def test_a_key_that_names_no_check_is_a_problem(self) -> None:
        problems = CHECK_SELECTION.problems_in_each(["label-year", "tray-count"], {"label-year": False, "no-such-check": True})
        self.assertEqual([key for key, _problem in problems], ["no-such-check"])


if __name__ == "__main__":
    unittest.main()
