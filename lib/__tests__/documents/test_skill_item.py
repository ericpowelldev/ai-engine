"""Tests of the handed skill built from a skill's fields."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

from lib.documents.routing import FILETYPES_KEY, WIRING_KEY
from lib.documents.skill_item import handed_skill
from lib.forms.skill import INPUT_FIELD, TEXT_NAME_FIELD, TRIGGERED_BY_ANY, TRIGGERED_BY_FIELD

# CONSTANTS ---------------------------------------------------------------- #

FIELDS = {"description": "Set out the tables.", "body": "Set them out.", TRIGGERED_BY_FIELD: TRIGGERED_BY_ANY, INPUT_FIELD: "", FILETYPES_KEY: [], WIRING_KEY: {}}

# CORE - TESTS ---------------------------------------------------------------- #


class HandedSkillTest(unittest.TestCase):
    def test_a_text_name_is_kept_apart_from_the_name_only_when_given(self) -> None:
        named = handed_skill("swap-set", FIELDS, "/shop", "/shop/set", text_name="swap--set")
        self.assertEqual((named["name"], named[TEXT_NAME_FIELD]), ("swap-set", "swap--set"))
        self.assertNotIn(TEXT_NAME_FIELD, handed_skill("swap-set", FIELDS, "/shop", "/shop/set"))


if __name__ == "__main__":
    unittest.main()
