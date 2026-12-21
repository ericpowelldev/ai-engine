"""Tests of the checks of option values, of checking a set of options, and of the settings file that a wiring writes for its script."""

# IMPORTS ---------------------------------------------------------------- #

import shutil
import tempfile
import unittest
from pathlib import Path

from lib.options.number_checks import is_count, is_filled_text, is_positive_number
from lib.options.settings_file import CheckedOptions, OptionCheck, check_options, read_settings, render_settings

# CORE - OPTIONS TESTS ---------------------------------------------------------------- #


class IsCountTest(unittest.TestCase):
    def test_a_whole_number_at_or_above_the_minimum_is_a_count(self) -> None:
        self.assertTrue(is_count(0))
        self.assertTrue(is_count(5, 5))

    def test_below_the_minimum_a_fraction_a_boolean_or_a_text_is_no_count(self) -> None:
        for value, minimum in ((4, 5), (-1, 0), (1.0, 0), (True, 0), (False, 0), ("3", 0), (None, 0)):
            self.assertFalse(is_count(value, minimum), value)


class IsPositiveNumberTest(unittest.TestCase):
    def test_whole_and_fractional_numbers_above_zero_pass(self) -> None:
        self.assertTrue(is_positive_number(1))
        self.assertTrue(is_positive_number(0.25))

    def test_zero_below_zero_non_finite_boolean_and_text_fail(self) -> None:
        for value in (0, -2, 0.0, float("inf"), float("nan"), True, "5", None):
            self.assertFalse(is_positive_number(value), value)


class IsFilledTextTest(unittest.TestCase):
    def test_only_a_text_that_is_not_empty_is_filled(self) -> None:
        self.assertTrue(is_filled_text("x"))
        for value in ("", None, 3, ["x"]):
            self.assertFalse(is_filled_text(value), value)


class SettingsFileTest(unittest.TestCase):
    checks = {"limit": is_count, "folder": is_filled_text, "wait": is_positive_number}

    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.path = self.folder / "module" / "watcher-options.json"

    def write(self, text: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(text, encoding="utf-8")

    def test_rendered_values_read_back_equal(self) -> None:
        values = {"limit": 3, "folder": "/state", "wait": 1.5}
        self.write(render_settings(values))
        self.assertEqual(read_settings(self.path, self.checks), values)

    def test_only_the_checked_keys_are_given(self) -> None:
        self.write(render_settings({"limit": 3, "folder": "/s", "wait": 2, "extra": True}))
        self.assertEqual(set(read_settings(self.path, self.checks)), set(self.checks))

    def test_a_missing_key_or_a_failing_value_gives_none(self) -> None:
        for values in ({"limit": 3, "folder": "/s"}, {"limit": -1, "folder": "/s", "wait": 2}, {"limit": 3, "folder": "", "wait": 2}):
            self.write(render_settings(values))
            self.assertIsNone(read_settings(self.path, self.checks), values)

    def test_a_missing_file_bad_json_or_a_non_object_gives_none(self) -> None:
        self.assertIsNone(read_settings(self.path, self.checks))
        for text in ("{not json", "[1, 2]", ""):
            self.write(text)
            self.assertIsNone(read_settings(self.path, self.checks), text)

    def test_no_checks_read_any_object_as_empty_values(self) -> None:
        self.write(render_settings({"a": 1}))
        self.assertEqual(read_settings(self.path, {}), {})


class CheckOptionsTest(unittest.TestCase):
    checks = {"limit": OptionCheck(is_count, "a whole number"), "wait": OptionCheck(is_positive_number, "a number above zero")}

    def test_passing_options_are_the_values_and_unchecked_ones_are_left_out(self) -> None:
        checked = check_options({"limit": 2, "wait": 0.5, "extra": "x"}, self.checks)
        self.assertEqual(checked, CheckedOptions({"limit": 2, "wait": 0.5}, []))

    def test_each_failing_or_absent_option_is_one_problem_that_names_it_and_what_it_must_be(self) -> None:
        checked = check_options({"limit": -1}, self.checks)
        self.assertEqual(checked.values, {})
        self.assertEqual(len(checked.problems), 2)
        for (name, check), problem in zip(self.checks.items(), checked.problems):
            self.assertIn(name, problem)
            self.assertIn(check.wanted, problem)


if __name__ == "__main__":
    unittest.main()
