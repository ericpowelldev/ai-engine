"""Tests of the neutral wiring of checks: the choice of which checks run, and the declaration with its file patterns as regular expressions."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import json
import sys
import unittest
from pathlib import Path

from lib.patterns.file_patterns import pattern_expression

# CONSTANTS ---------------------------------------------------------------- #

SHARED_FOLDER = Path(__file__).resolve().parents[3] / "wiring" / "shared"

# HELPERS ---------------------------------------------------------------- #


def shared_file(name: str):
    """Load one file of the neutral wiring by its path, writing no bytecode into the module's folder."""
    spec = importlib.util.spec_from_file_location(f"content_type_checks_{name}", SHARED_FOLDER / f"{name}.py")
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


# VARIABLES ---------------------------------------------------------------- #

DECLARATIONS = shared_file("declarations")
CHECK_SELECTION = shared_file("check_selection")

# CORE - TESTS ---------------------------------------------------------------- #


class DeclarationTest(unittest.TestCase):
    def test_the_declaration_carries_the_moment_the_answer_the_script_the_expressions_and_the_time_limit(self) -> None:
        fields = {"when": "before_write", "on_finding": "warns", "script": "/checks/label-year/check.py", "filetypes": ["labels/**/*.txt"], "rule": "labels-need-a-year"}
        declaration = json.loads(DECLARATIONS.declaration_text("label-year", fields, 7))
        self.assertEqual(
            declaration,
            {
                "name": "label-year",
                "moment": "before_write",
                "on_finding": "warns",
                "script": fields["script"],
                "patterns": [pattern_expression("labels/**/*.txt").pattern],
                "timeout_seconds": 7,
            },
        )
        self.assertEqual(json.loads(DECLARATIONS.declaration_text("tidy-desk", {**fields, "filetypes": []}, 7))["patterns"], [])
        self.assertTrue(DECLARATIONS.declaration_path("label-year").endswith("label-year.json"))


class CheckSelectionTest(unittest.TestCase):
    def test_each_decides_by_the_name_with_underscores_and_the_enabled_field_decides_otherwise(self) -> None:
        each = {"label_year": True, "label_size": False, "tray_count": "no"}
        found = {
            name: CHECK_SELECTION.is_enabled(name, fields, each)
            for name, fields in (("label-year", {"enabled": False}), ("label-size", {}), ("tray-count", {}), ("seed-dates", {"enabled": False}))
        }
        self.assertEqual(found, {"label-year": True, "label-size": False, "tray-count": True, "seed-dates": False})

    def test_a_key_that_names_no_check_and_a_value_that_is_not_true_or_false_are_problems(self) -> None:
        problems = CHECK_SELECTION.problems_in_each(["label-year", "tray-count"], {"label-year": False, "label_year": True, "tray_count": "no"})
        self.assertEqual([key for key, _problem in problems], ["label-year", "tray_count"])


if __name__ == "__main__":
    unittest.main()
