"""Tests of the comparison of two settings objects, of the ignore patterns, of the ignored changes that the file keeps, and of the report against the settings that the log keeps."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.writer import Writer
from baseline.features.wiring.wiring_load import PHASE_HAND

from .....wiring_test_kit import BRAND, MODULE_FOLDER, PROFILE_NAME, connector_context

# VARIABLES ---------------------------------------------------------------- #

COMPARE = wiring_file(MODULE_FOLDER, "settings", BRAND, "outside_changes")
SETTINGS_FILE = wiring_file(MODULE_FOLDER, "settings", BRAND, "settings_file")

# CORE - TESTS ---------------------------------------------------------------- #


class DifferencesTest(unittest.TestCase):
    def paths(self, written: dict, current: dict) -> list:
        """Give only the paths of the differences."""
        return [path for path, _text in COMPARE.differences(written, current)]

    def test_equal_settings_have_no_difference(self) -> None:
        settings = {"a": {"b": [1, {"c": 2}]}, "d": "x"}
        self.assertEqual(COMPARE.differences(settings, {"d": "x", "a": {"b": [{"c": 2}, 1]}}), [])

    def test_a_changed_value_is_one_difference_at_its_dotted_path(self) -> None:
        (found,) = COMPARE.differences({"a": {"b": 1}}, {"a": {"b": 2}})
        self.assertEqual(found[0], "a.b")
        self.assertIn("1", found[1])
        self.assertIn("2", found[1])

    def test_a_value_of_another_type_is_a_change_even_when_python_calls_them_equal(self) -> None:
        self.assertEqual(self.paths({"a": 1}, {"a": True}), ["a"])

    def test_an_added_key_and_a_removed_key_are_each_one_difference(self) -> None:
        self.assertEqual(self.paths({"a": 1, "b": {"c": 1}}, {"a": 1, "b": {"d": 1}}), ["b.c", "b.d"])

    def test_a_removed_and_an_added_list_item_are_each_one_difference_at_the_lists_path(self) -> None:
        found = COMPARE.differences({"p": {"allow": ["A", "B"]}}, {"p": {"allow": ["B", "C"]}})
        self.assertEqual([path for path, _text in found], ["p.allow", "p.allow"])
        self.assertIn("removed", found[0][1])
        self.assertIn('"A"', found[0][1])
        self.assertIn("added", found[1][1])
        self.assertIn('"C"', found[1][1])

    def test_a_reordered_list_has_no_difference_and_an_object_item_is_compared_by_value(self) -> None:
        self.assertEqual(COMPARE.differences({"l": [{"k": 1}, {"k": 2}]}, {"l": [{"k": 2}, {"k": 1}]}), [])
        self.assertEqual(self.paths({"l": [{"k": 1}]}, {"l": [{"k": 2}]}), ["l", "l"])

    def test_a_value_that_is_a_list_in_one_and_an_object_in_the_other_is_one_change(self) -> None:
        self.assertEqual(self.paths({"a": []}, {"a": {}}), ["a"])


class IgnoredTest(unittest.TestCase):
    def test_a_pattern_matches_the_whole_path_and_a_star_stands_for_any_text_with_dots(self) -> None:
        self.assertTrue(COMPARE.is_ignored("a.b.c", ["a.*"]))
        self.assertTrue(COMPARE.is_ignored("a.b", ["a.b"]))
        self.assertFalse(COMPARE.is_ignored("a.b.c", ["a.b"]))
        self.assertFalse(COMPARE.is_ignored("x.b", ["a.*"]))

    def test_no_pattern_ignores_nothing_and_the_match_is_case_sensitive(self) -> None:
        self.assertFalse(COMPARE.is_ignored("a", []))
        self.assertFalse(COMPARE.is_ignored("Model", ["model"]))


class KeptChangesTest(unittest.TestCase):
    def kept(self, written: dict, current: dict, merged: dict, patterns: list) -> dict:
        """Give the merged settings with the ignored changes between the written and the current ones made in them."""
        return SETTINGS_FILE.with_kept_changes(merged, COMPARE.ignored_changes(written, current, patterns))

    def test_an_ignored_change_wins_over_the_merged_settings_and_any_other_does_not(self) -> None:
        written, current = {"model": "small", "theme": "dark"}, {"model": "large", "theme": "light"}
        self.assertEqual(self.kept(written, current, written, ["model"]), {"model": "large", "theme": "dark"})

    def test_an_ignored_setting_that_nobody_changed_follows_the_merged_settings(self) -> None:
        written = {"model": "small"}
        self.assertEqual(self.kept(written, dict(written), {"model": "medium"}, ["model"]), {"model": "medium"})

    def test_an_added_a_removed_and_a_nested_ignored_setting_are_kept(self) -> None:
        written = {"effort": "low", "ui": {"size": 1, "tone": "calm"}}
        current = {"picks": {"a.b": 1}, "ui": {"size": 2, "tone": "loud"}}
        self.assertEqual(self.kept(written, current, written, ["effort", "picks*", "ui.size"]), {"picks": {"a.b": 1}, "ui": {"size": 2, "tone": "calm"}})

    def test_the_merged_settings_stay_as_they_are(self) -> None:
        merged = {"ui": {"size": 1}}
        self.kept(merged, {"ui": {"size": 2}}, merged, ["ui.size"])
        self.assertEqual(merged, {"ui": {"size": 1}})


class ReportTest(unittest.TestCase):
    def report_after_a_hand_change(self, value: object) -> list:
        """Wire a settings file whose log entry keeps the value, change the file by hand, and give the messages of the next report."""
        with tempfile.TemporaryDirectory() as folder:
            wired = Path(folder) / "wired"
            first = Writer(wired, brand=BRAND, profile=PROFILE_NAME)
            first.for_connector("agent", "settings").write("settings.json", '{"model": "small"}', value=value)
            first.finish(Issues())
            (wired / "settings.json").write_text('{"model": "large"}', encoding="utf-8")
            issues = Issues()
            writer = Writer(wired, brand=BRAND, profile=PROFILE_NAME)
            COMPARE.report_outside_changes(connector_context(Path(folder), "report_outside_changes", PHASE_HAND, writer, issues))
            return [issue.message for issue in issues]

    def test_a_hand_change_is_named_from_the_value_that_the_log_keeps(self) -> None:
        (message,) = self.report_after_a_hand_change({"model": "small"})
        self.assertIn("model", message)
        self.assertIn("small", message)
        self.assertIn("large", message)

    def test_a_file_with_no_logged_value_is_left_alone(self) -> None:
        self.assertEqual(self.report_after_a_hand_change(None), [])


if __name__ == "__main__":
    unittest.main()
