"""Tests of the handed skill built from a skill's fields."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from lib.documents.routing import FILETYPES_KEY, WIRING_KEY
from lib.documents.skill_item import handed_skill, read_skill
from lib.forms.skill import INPUT_FIELD, KIND_FIELD, TEXT_NAME_FIELD, TRIGGERED_BY_ANY, TRIGGERED_BY_FIELD

# CONSTANTS ---------------------------------------------------------------- #

FIELDS = {"description": "Set out the tables.", "body": "Set them out.", TRIGGERED_BY_FIELD: TRIGGERED_BY_ANY, INPUT_FIELD: "", FILETYPES_KEY: [], WIRING_KEY: {}}

# CORE - TESTS ---------------------------------------------------------------- #


class HandedSkillTest(unittest.TestCase):
    def test_a_text_name_is_kept_apart_from_the_name_only_when_given(self) -> None:
        named = handed_skill("swap-set", FIELDS, "/shop", "/shop/set", text_name="swap--set")
        self.assertEqual((named["name"], named[TEXT_NAME_FIELD]), ("swap-set", "swap--set"))
        self.assertNotIn(TEXT_NAME_FIELD, handed_skill("swap-set", FIELDS, "/shop", "/shop/set"))

    def test_a_kind_is_handed_only_when_given(self) -> None:
        self.assertEqual(handed_skill("swap-set", FIELDS, "/shop", "/shop/set", kind="step")[KIND_FIELD], "step")
        self.assertNotIn(KIND_FIELD, handed_skill("swap-set", FIELDS, "/shop", "/shop/set"))


class ReadSkillTest(unittest.TestCase):
    def read(self, frontmatter: str):
        """Read a skill with the given frontmatter lines."""
        with tempfile.TemporaryDirectory() as temporary:
            (Path(temporary) / "README.md").write_text(f"---\n{frontmatter}\n---\n\nSet them out.\n", encoding="utf-8")
            return read_skill(Path(temporary))

    def test_a_skill_of_the_right_form_has_no_problem(self) -> None:
        fields, problems = self.read("description: Set out.")
        self.assertEqual((fields["description"], problems), ("Set out.", []))

    def test_a_fault_of_the_form_is_reported_and_gives_no_fields(self) -> None:
        fields, problems = self.read("description: Set out.\ninput: [1]")
        self.assertIsNone(fields)
        self.assertEqual(len(problems), 1)


if __name__ == "__main__":
    unittest.main()
