"""Tests of the filling of env placeholders in settings."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]

# VARIABLES ---------------------------------------------------------------- #

ENVS = wiring_file(MODULE_FOLDER, "shared", "env_placeholders")

# CORE - TESTS ---------------------------------------------------------------- #


class EnvPlaceholdersTest(unittest.TestCase):
    def test_each_placeholder_is_filled_at_any_depth_and_one_that_cannot_be_filled_stays_with_a_problem(self) -> None:
        problems = []
        settings = {"paths": ["{{ENV:SHOP}}/labels", "{{ENV:MISSING}}"], "token": "{{ENV:KEY}}", "count": 3}
        filled = ENVS.fill_envs(settings, {"SHOP": "/shop"}, lambda name: name == "KEY", problems)
        self.assertEqual(filled, {"paths": ["/shop/labels", "{{ENV:MISSING}}"], "token": "{{ENV:KEY}}", "count": 3})
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("MISSING" in problem for problem in problems))
        self.assertTrue(any("KEY" in problem and "secret" in problem for problem in problems))
        self.assertEqual(settings["paths"][0], "{{ENV:SHOP}}/labels")


if __name__ == "__main__":
    unittest.main()
