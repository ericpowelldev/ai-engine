"""Tests of the comparison of two settings objects and of the ignore patterns."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import sys
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

SHARED_FOLDER = Path(__file__).resolve().parents[3] / "wiring" / "shared"

# HELPERS ---------------------------------------------------------------- #


def load_compare():
    """Load the comparison's file by its path, writing no bytecode into the module's folder."""
    spec = importlib.util.spec_from_file_location("content_type_settings_compare", SHARED_FOLDER / "compare.py")
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


# VARIABLES ---------------------------------------------------------------- #

COMPARE = load_compare()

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


if __name__ == "__main__":
    unittest.main()
