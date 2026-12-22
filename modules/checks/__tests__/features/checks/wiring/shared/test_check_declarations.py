"""Tests of the neutral wiring of checks: the declaration with its file patterns as regular expressions."""

# IMPORTS ---------------------------------------------------------------- #

import json
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from lib.patterns.file_patterns import pattern_expression

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]

# VARIABLES ---------------------------------------------------------------- #

DECLARATIONS = wiring_file(MODULE_FOLDER, "checks", "shared", "declarations")

# CORE - TESTS ---------------------------------------------------------------- #


class DeclarationTest(unittest.TestCase):
    def test_the_declaration_carries_each_check_in_order_with_its_expressions_and_the_time_limit(self) -> None:
        first = {"when": "before_write", "on_finding": "warns", "script": "/checks/b/scripts/check.py", "filetypes": ["labels/**/*.txt"]}
        second = {"when": "before_write", "on_finding": "blocks", "script": "/checks/a/scripts/check.py"}
        declaration = json.loads(DECLARATIONS.declaration_text([("b", first), ("a", second)], 7))
        self.assertEqual(declaration["timeout_seconds"], 7)
        self.assertEqual([check["name"] for check in declaration["checks"]], ["b", "a"])
        self.assertEqual(declaration["checks"][0]["patterns"], [pattern_expression("labels/**/*.txt").pattern])
        self.assertEqual(declaration["checks"][1]["patterns"], [])

    def test_the_path_of_a_declaration_is_one_for_its_values_of_when_and_apart_from_others(self) -> None:
        self.assertEqual(DECLARATIONS.declaration_path(["before_write", "before_write"]), DECLARATIONS.declaration_path(["before_write"]))
        self.assertNotEqual(DECLARATIONS.declaration_path(["before_write"]), DECLARATIONS.declaration_path(["before_shell"]))


if __name__ == "__main__":
    unittest.main()
