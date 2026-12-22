"""Tests of the settings merge."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from baseline.features.profiles.merge import is_empty_value, lay_over

# CORE - MERGE TESTS ---------------------------------------------------------------- #


class LayOverTest(unittest.TestCase):
    def test_objects_join_and_lists_replace(self) -> None:
        base = {"a": {"x": 1, "y": [1, 2]}, "b": 1}
        sources = {"a.x": "one", "a.y": "one", "b": "one"}
        lay_over(base, sources, {"a": {"y": [3]}, "c": {"d": 4}}, "two")
        self.assertEqual(base, {"a": {"x": 1, "y": [3]}, "b": 1, "c": {"d": 4}})
        self.assertEqual(sources, {"a.x": "one", "a.y": "two", "b": "one", "c.d": "two"})

    def test_an_empty_list_replaces(self) -> None:
        base = {"a": [1, 2], "b": {"c": [1]}}
        sources = {"a": "one", "b.c": "one"}
        lay_over(base, sources, {"a": [], "b": {"c": []}}, "two")
        self.assertEqual(base, {"a": [], "b": {"c": []}})
        self.assertEqual(sources, {"a": "two", "b.c": "two"})

    def test_empty_text_object_and_null_never_replace(self) -> None:
        base = {"a": "kept", "b": {"x": 1}, "c": 5}
        sources = {"a": "one", "b.x": "one", "c": "one"}
        lay_over(base, sources, {"a": "", "b": {}, "c": None}, "two")
        self.assertEqual(base, {"a": "kept", "b": {"x": 1}, "c": 5})
        self.assertEqual(set(sources.values()), {"one"})

    def test_false_and_zero_replace(self) -> None:
        base = {"a": True, "b": 5}
        lay_over(base, {"a": "one", "b": "one"}, {"a": False, "b": 0}, "two")
        self.assertEqual(base, {"a": False, "b": 0})

    def test_a_key_the_base_lacks_is_set_even_when_empty(self) -> None:
        base: dict = {}
        sources: dict = {}
        lay_over(base, sources, {"a": "", "b": []}, "two")
        self.assertEqual(base, {"a": "", "b": []})
        self.assertEqual(sources, {"a": "two", "b": "two"})

    def test_a_value_replacing_an_object_drops_its_old_sources(self) -> None:
        base = {"a": {"x": 1}}
        sources = {"a.x": "one"}
        lay_over(base, sources, {"a": "flat"}, "two")
        self.assertEqual(sources, {"a": "two"})

    def test_an_object_replacing_a_value_gets_a_source_per_leaf(self) -> None:
        base = {"a": 1}
        sources = {"a": "one"}
        lay_over(base, sources, {"a": {"x": {"y": 1}, "z": 2}}, "two")
        self.assertEqual(sources, {"a.x.y": "two", "a.z": "two"})

    def test_the_layer_is_not_shared_with_the_result(self) -> None:
        layer = {"a": {"b": [1]}}
        base: dict = {}
        lay_over(base, {}, layer, "one")
        base["a"]["b"].append(2)
        self.assertEqual(layer, {"a": {"b": [1]}})


class IsEmptyValueTest(unittest.TestCase):
    def test_which_values_are_empty(self) -> None:
        for value in (None, "", {}):
            self.assertTrue(is_empty_value(value))
        for value in ([], False, 0, "x", {"a": 1}):
            self.assertFalse(is_empty_value(value))


if __name__ == "__main__":
    unittest.main()
