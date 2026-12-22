"""Tests of lookup.py: the script that prints each module's definition of a name from the wired folder's definitions file."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import module_text_of
from baseline.features.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from lib.files.python_file import load_python_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[4]

# VARIABLES ---------------------------------------------------------------- #

helpers = load_python_file(MODULE_FOLDER / "__tests__" / "features" / "lookup" / "lookup_test_case.py", "content_lookup_test_case", once=True)
lookup = helpers.lookup
run_lookup = helpers.run_lookup
fixture_fields = helpers.fixture_fields
NOTES_MODULE = helpers.NOTES_MODULE
EXTRA_MODULE = helpers.EXTRA_MODULE

# CORE - TESTS ---------------------------------------------------------------- #


class LookupScriptTest(helpers.WiredGardenCase):
    def test_a_script_started_for_another_module_or_none_exits_two(self) -> None:
        for environ in ({WIRED_FOLDER_VARIABLE: str(self.result.wired_folder)}, {**self.session, MODULE_FOLDER_VARIABLE: str(NOTES_MODULE)}):
            with self.subTest(environ=environ):
                self.assertEqual(run_lookup(["mint"], environ)[0], USAGE_EXIT_CODE)

    def test_a_replaced_entry_shows_each_module_s_wording_in_load_order_with_the_later_one_in_effect(self) -> None:
        code, lines = run_lookup(["mint"], self.session)
        self.assertEqual(code, 0)
        notes_line = f"- {module_text_of(NOTES_MODULE)}"
        extra_line = f"- {module_text_of(EXTRA_MODULE)}{lookup.IN_EFFECT_MARK}"
        self.assertEqual(lines[:2], ["# plants/mint", notes_line])
        later = lines.index(extra_line)
        self.assertEqual(json.loads("\n".join(lines[2:later])), fixture_fields(NOTES_MODULE, "mint"))
        self.assertEqual(json.loads("\n".join(lines[later + 1 :])), fixture_fields(EXTRA_MODULE, "mint"))

    def test_a_skill_is_found_under_the_skills_and_a_content_type_limits_the_search(self) -> None:
        code, lines = run_lookup(["water-beds"], self.session)
        self.assertEqual((code, lines[0]), (0, "# skills/water-beds"))
        self.assertEqual(lines[1], f"- {module_text_of(NOTES_MODULE)}{lookup.IN_EFFECT_MARK}")
        self.assertEqual(run_lookup(["water-beds", "--content-type", "plants"], self.session)[0], FAILURE_EXIT_CODE)

    def test_an_unknown_name_exits_one_and_an_unknown_content_type_exits_two(self) -> None:
        self.assertEqual(run_lookup(["thyme"], self.session), (FAILURE_EXIT_CODE, []))
        self.assertEqual(run_lookup(["mint", "--content-type", "trees"], self.session)[0], USAGE_EXIT_CODE)

    def test_no_wired_folder_or_one_without_its_definitions_file_exits_two(self) -> None:
        self.assertEqual(run_lookup(["mint"], {})[0], USAGE_EXIT_CODE)
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(run_lookup(["mint"], {WIRED_FOLDER_VARIABLE: empty})[0], USAGE_EXIT_CODE)


if __name__ == "__main__":
    unittest.main()
