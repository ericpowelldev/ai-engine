"""Tests of the form of a handed skill."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import unittest

from lib.forms.skill import TRIGGERED_BY_ANY, TRIGGERED_BY_VALUES, build_skill, skill_problem

# CORE - SKILL FORM TESTS ---------------------------------------------------------------- #


class SkillFormTest(unittest.TestCase):
    def test_a_built_skill_is_in_the_form_and_leaves_out_what_is_not_given(self) -> None:
        module_folder, folder = os.path.abspath("/m"), os.path.abspath("/m/content/flows/bake")
        full = build_skill("bake", "Bake.", "Steps.", input_hint="the loaf", filetypes=["*.dough"], brand_keys={"brandx": {"model": "small"}}, text_name="day--README", content_type="flows", module_folder=module_folder, folder=folder, kind="step")
        self.assertIsNone(skill_problem(full))
        plain = build_skill("bake", "Bake.", "")
        self.assertIsNone(skill_problem(plain))
        self.assertEqual(plain["triggered_by"], TRIGGERED_BY_ANY)
        self.assertFalse({"input", "filetypes", "brand_keys", "text_name", "module_folder", "folder", "kind"} & set(plain))
        self.assertIsNone(skill_problem({"name": "bake", "description": "Bake.", "body": ""}))

    def test_each_value_of_triggered_by_is_in_the_form(self) -> None:
        for value in TRIGGERED_BY_VALUES:
            self.assertIsNone(skill_problem(build_skill("bake", "Bake.", "Steps.", triggered_by=value)), value)

    def test_each_wrong_field_is_a_problem_that_names_it(self) -> None:
        good = build_skill("bake", "Bake.", "Steps.")
        wrong = {
            "name": "../bake",
            "description": " ",
            "body": None,
            "triggered_by": "nobody",
            "content_type": "Two Words",
            "input": " ",
            "filetypes": ["./*.py"],
            "brand_keys": {"Brand X": {}},
            "kind": 3,
            "text_name": 3,
            "module_folder": "relative",
            "folder": "relative",
        }
        for field, value in wrong.items():
            with self.subTest(field=field):
                self.assertIn(field, skill_problem({**good, field: value}))
        self.assertIsNotNone(skill_problem("bake"))
        self.assertIsNotNone(skill_problem({**good, "brand_keys": {"brandx": "small"}}))


if __name__ == "__main__":
    unittest.main()
