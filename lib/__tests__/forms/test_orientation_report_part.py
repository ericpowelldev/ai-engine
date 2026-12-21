"""Tests of the orientation report part form: a text or a script."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
import unittest

from lib.forms.orientation_report_part import (
    build_script_part,
    build_text_part,
    is_script_part,
    orientation_report_part_problem,
    script_part_words,
)
from lib.runs.runs import run_words

# CORE - ORIENTATION REPORT PART TESTS ---------------------------------------------------------------- #


class OrientationReportPartTest(unittest.TestCase):
    def test_an_orientation_part_is_a_text_or_a_script(self) -> None:
        self.assertIsNone(orientation_report_part_problem(build_text_part("state", "")))
        self.assertIsNone(orientation_report_part_problem(build_script_part("predicted", "/modules/activities", "predict")))
        self.assertIsNone(orientation_report_part_problem({"name": "p", "module_folder": "/m", "script": "s"}))
        refused = (
            {"name": "p"},
            {"text": "a"},
            {"name": "p", "text": "a", "script": "s", "module_folder": "/m"},
            {"name": "p", "script": "s"},
            {"name": "p", "module_folder": "/m", "script": "s", "arguments": "--all"},
            {"name": "p", "module_folder": "/m", "script": "s", "arguments": [1]},
            {"name": "p", "module": "/m", "script": "s"},
        )
        for value in refused:
            with self.subTest(value=value):
                self.assertIsNotNone(orientation_report_part_problem(value))

    def test_a_script_part_runs_with_its_own_arguments_only(self) -> None:
        part = build_script_part("predicted", "/modules/activities", "predict", ["--limit", "2"])
        self.assertTrue(is_script_part(part))
        self.assertFalse(is_script_part(build_text_part("state", "x")))
        self.assertEqual(part["module_folder"], "/modules/activities")
        words = script_part_words("/engine", "/wired", part)
        self.assertEqual(words, run_words("/engine", "/wired", "/modules/activities", "predict", ["--limit", "2"]))
        self.assertEqual(words[0], sys.executable)
        self.assertEqual(words[-2:], ["--limit", "2"])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
