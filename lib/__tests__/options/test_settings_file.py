"""Tests of checking a set of options, and of the settings file that a wiring writes for its script."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from lib.forms.handed import is_text
from lib.options.number_checks import is_count, is_positive_number
from lib.options.settings_file import CheckedOptions, OptionCheck, check_options, read_options, read_settings, render_settings

# CORE - SETTINGS FILE TESTS ---------------------------------------------------------------- #


class SettingsFileTest(unittest.TestCase):
    checks = {"limit": is_count, "folder": is_text, "wait": is_positive_number}

    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.path = self.folder / "module" / "watcher-options.json"

    def write(self, text: str) -> None:
        """Write the settings file."""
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

    defaults = {"limit": 7, "wait": 1.5}

    def test_passing_options_are_the_values_and_unchecked_ones_are_left_out(self) -> None:
        checked = check_options({"limit": 2, "wait": 0.5, "extra": "x"}, self.checks, self.defaults)
        self.assertEqual(checked, CheckedOptions({"limit": 2, "wait": 0.5}, []))

    def test_each_failing_or_absent_option_takes_its_default_with_one_problem_that_names_it_and_what_it_must_be(self) -> None:
        checked = check_options({"limit": -1}, self.checks, self.defaults)
        self.assertEqual(checked.values, self.defaults)
        self.assertEqual(len(checked.problems), 2)
        for (name, check), problem in zip(self.checks.items(), checked.problems):
            self.assertIn(name, problem)
            self.assertIn(check.wanted, problem)
            self.assertIn("so its default applies", problem)

    def test_a_default_that_is_an_object_is_a_copy(self) -> None:
        defaults = {"limit": {"a": 1}}
        checked = check_options({}, {"limit": OptionCheck(is_count, "a whole number")}, defaults)
        checked.values["limit"]["a"] = 2
        self.assertEqual(defaults, {"limit": {"a": 1}})


class ReadOptionsTest(unittest.TestCase):
    checks = {"wait": OptionCheck(is_positive_number, "a number above zero")}

    def read(self, options: dict):
        """Read the group `oven` of the options, and give the values with the issues' messages."""
        added = []
        issues = SimpleNamespace(add=lambda source, message: added.append(message), module_source=str)
        context = SimpleNamespace(options=options, option_defaults={"oven": {"wait": 9}}, issues=issues, module_key="bakery")
        return read_options(context, self.checks, group="oven"), added

    def test_an_option_of_a_group_is_read_from_the_group(self) -> None:
        self.assertEqual(self.read({"oven": {"wait": 2}, "wait": 5}), ({"wait": 2}, []))

    def test_a_missing_group_takes_the_defaults_with_no_issue(self) -> None:
        self.assertEqual(self.read({}), ({"wait": 9}, []))

    def test_a_malformed_group_takes_the_defaults_with_one_issue(self) -> None:
        values, added = self.read({"oven": 3})
        self.assertEqual(values, {"wait": 9})
        self.assertEqual(len(added), 1)
        self.assertIn("oven", added[0])

    def test_a_failing_option_of_a_group_is_named_with_the_group(self) -> None:
        values, [message] = self.read({"oven": {"wait": 0}})
        self.assertEqual(values, {"wait": 9})
        self.assertIn("oven.wait", message)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
