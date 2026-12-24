"""Tests of the neutral wiring of checks: the declaration with its file patterns as regular expressions, and the rounds of scripts of one event."""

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
        first = {"when": "before_write", "on_finding": "warns", "script": "/checks/b/scripts/check.py", "filetypes": ["labels/**/*.txt"], "needs": ["new_text"]}
        second = {"when": "before_write", "on_finding": "blocks", "script": "/checks/a/scripts/check.py"}
        declaration = json.loads(DECLARATIONS.declaration_text([("b", first), ("a", second)], DECLARATIONS.RunSettings(7, 40, "/sessions", "/reader.py")))
        settings = {"timeout_seconds": 7, "message_limit": 40, "sessions_folder": "/sessions", "transcript_reader": "/reader.py"}
        self.assertEqual({name: declaration[name] for name in settings}, settings)
        self.assertEqual([check["name"] for check in declaration["checks"]], ["b", "a"])
        self.assertEqual(declaration["checks"][0]["patterns"], [pattern_expression("labels/**/*.txt").pattern])
        self.assertEqual(declaration["checks"][1]["patterns"], [])
        self.assertEqual([check["needs"] for check in declaration["checks"]], [["new_text"], []])

    def test_the_path_of_a_declaration_is_one_for_its_values_of_when_and_apart_from_others(self) -> None:
        self.assertEqual(DECLARATIONS.declaration_path(["before_write", "before_write"]), DECLARATIONS.declaration_path(["before_write"]))
        self.assertNotEqual(DECLARATIONS.declaration_path(["before_write"]), DECLARATIONS.declaration_path(["before_shell"]))

    def test_each_correction_is_a_round_of_its_own_and_all_others_are_one(self) -> None:
        cases = ((["blocks", "warns"], 1), (["corrects"], 1), (["corrects", "warns", "blocks"], 2), (["corrects", "corrects"], 2), (["corrects", "corrects", "warns"], 3))
        for on_findings, rounds in cases:
            with self.subTest(on_findings=on_findings):
                self.assertEqual(DECLARATIONS.script_rounds(on_findings), rounds)


if __name__ == "__main__":
    unittest.main()
