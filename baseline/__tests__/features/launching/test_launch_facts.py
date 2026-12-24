"""Tests of the check of the launch facts that a brand's wiring hands."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from baseline.features.launching.launch_facts import (
    CONFIG_FOLDER_VARIABLE_KEY,
    DESKTOP_APP_LABEL_KEY,
    DESKTOP_KEY,
    DESKTOP_MAC_APP_KEY,
    DESKTOP_VARIABLE_KEY,
    DESKTOP_WINDOWS_PROGRAM_KEY,
    LAUNCH_FACTS_HANDOFF,
    PROGRAM_KEY,
    read_launch_facts,
)
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE

# HELPERS ---------------------------------------------------------------- #


def handed(**changes) -> dict:
    """Build a valid handed value for a made-up brand, with changes laid over it."""
    value = {PROGRAM_KEY: "brandx", CONFIG_FOLDER_VARIABLE_KEY: "BRANDX_HOME"}
    value.update(changes)
    return value


# CORE - LAUNCH FACTS TESTS ---------------------------------------------------------------- #


class ReadLaunchFactsTest(unittest.TestCase):
    def test_reads_the_required_facts(self):
        facts, problem = read_launch_facts(handed())
        self.assertIsNone(problem)
        self.assertEqual(facts.program, "brandx")
        self.assertEqual(facts.config_folder_variable, "BRANDX_HOME")
        self.assertIsNone(facts.desktop)

    def test_reads_the_desktop_facts(self):
        desktop = {DESKTOP_VARIABLE_KEY: "BRANDX_APP_HOME", DESKTOP_APP_LABEL_KEY: "the BrandX app"}
        facts, problem = read_launch_facts(handed(**{DESKTOP_KEY: desktop}))
        self.assertIsNone(problem)
        self.assertEqual(facts.desktop.variable, "BRANDX_APP_HOME")
        self.assertEqual(facts.desktop.app_label, "the BrandX app")

    def test_reads_the_app_of_each_platform_and_refuses_an_empty_one(self):
        facts, problem = read_launch_facts(handed(**{DESKTOP_KEY: {DESKTOP_MAC_APP_KEY: "BrandX", DESKTOP_WINDOWS_PROGRAM_KEY: "brandx-app"}}))
        self.assertIsNone(problem)
        self.assertEqual((facts.desktop.mac_app, facts.desktop.windows_program), ("BrandX", "brandx-app"))
        for key in (DESKTOP_MAC_APP_KEY, DESKTOP_WINDOWS_PROGRAM_KEY):
            facts, problem = read_launch_facts(handed(**{DESKTOP_KEY: {key: " "}}))
            self.assertIsNone(facts)
            self.assertIn(key, problem)

    def test_each_desktop_part_is_optional(self):
        for desktop in ({}, {DESKTOP_VARIABLE_KEY: "BRANDX_APP_HOME"}, {DESKTOP_APP_LABEL_KEY: "the app"}):
            facts, problem = read_launch_facts(handed(**{DESKTOP_KEY: desktop}))
            self.assertIsNone(problem)
            self.assertIsNotNone(facts.desktop)

    def test_a_missing_or_empty_required_fact_is_a_problem(self):
        for key in (PROGRAM_KEY, CONFIG_FOLDER_VARIABLE_KEY):
            missing = handed()
            del missing[key]
            for value in (missing, handed(**{key: ""}), handed(**{key: "  "}), handed(**{key: 3})):
                facts, problem = read_launch_facts(value)
                self.assertIsNone(facts)
                self.assertIn(key, problem)

    def test_a_value_that_is_not_an_object_is_a_problem(self):
        for value in (None, "brandx", ["brandx"], 3):
            facts, problem = read_launch_facts(value)
            self.assertIsNone(facts)
            self.assertIn("object", problem)

    def test_a_key_the_form_lacks_is_a_problem(self):
        facts, problem = read_launch_facts(handed(extra="x"))
        self.assertIsNone(facts)
        self.assertIn("extra", problem)

    def test_a_bad_desktop_is_a_problem(self):
        bad = ("text", {DESKTOP_VARIABLE_KEY: ""}, {DESKTOP_APP_LABEL_KEY: 4}, {"other": "x"})
        for desktop in bad:
            facts, problem = read_launch_facts(handed(**{DESKTOP_KEY: desktop}))
            self.assertIsNone(facts)
            self.assertIn(DESKTOP_KEY, problem)

    def test_a_variable_that_is_no_name_or_a_refused_one_is_a_problem(self):
        for variable in ("Path", "HOME", WIRED_FOLDER_VARIABLE, "1ST", "X; rm", "A-B"):
            with self.subTest(variable=variable):
                self.assertIsNone(read_launch_facts(handed(**{CONFIG_FOLDER_VARIABLE_KEY: variable}))[0])
                self.assertIsNone(read_launch_facts(handed(**{DESKTOP_KEY: {DESKTOP_VARIABLE_KEY: variable}}))[0])

    def test_the_handoff_name_is_text(self):
        self.assertIsInstance(LAUNCH_FACTS_HANDOFF, str)
        self.assertTrue(LAUNCH_FACTS_HANDOFF)


if __name__ == "__main__":
    unittest.main()
