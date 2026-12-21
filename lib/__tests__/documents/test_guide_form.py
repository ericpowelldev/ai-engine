"""Tests of the form of a guide: its frontmatter, its fields, its brand keys, and the items of a folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from lib.documents.guide_form import (
    DEFAULT_TRIGGER,
    DESCRIPTION_LIMIT,
    ROUTING_LISTS,
    TRIGGERS,
    brand_keys_of,
    description_problem,
    guide_fields,
    guide_frontmatter_problem,
    visible_items,
)

# CORE - GUIDE FORM TESTS ---------------------------------------------------------------- #


class GuideFrontmatterTest(unittest.TestCase):
    def check(self, data: dict, limit=None, allow_filetypes: bool = True):
        return guide_frontmatter_problem(data, limit, allow_filetypes=allow_filetypes)

    def test_a_guide_with_only_a_description_has_no_problem(self) -> None:
        self.assertIsNone(self.check({"description": "A guide."}))

    def test_each_wrong_field_is_named(self) -> None:
        cases = {
            "description must be a text with something in it": {"description": " "},
            "input must be a text": {"description": "x", "input": [1]},
            f"trigger must be one of {', '.join(TRIGGERS)}": {"description": "x", "trigger": "sometimes"},
            "wiring platforms must be a list of text": {"description": "x", "wiring": {"platforms": "mac"}},
            "metadata must be a group": {"description": "x", "metadata": "soon"},
        }
        for expected, data in cases.items():
            self.assertEqual(self.check(data), expected)

    def test_a_description_over_its_limit_is_a_problem_and_no_limit_means_none(self) -> None:
        data = {"description": "x" * 20}
        self.assertIn(DESCRIPTION_LIMIT, self.check(data, 10))
        self.assertIsNone(self.check(data))
        self.assertIsNone(description_problem(data, 20))

    def test_filetypes_are_for_a_guide_that_allows_them(self) -> None:
        data = {"description": "x", "filetypes": ["*.till"]}
        self.assertIsNone(self.check(data, allow_filetypes=True))
        self.assertIsNotNone(self.check(data, allow_filetypes=False))


class GuideFieldsTest(unittest.TestCase):
    def test_a_missing_field_takes_its_plain_case(self) -> None:
        fields = guide_fields({"description": "x"}, "Body", allow_filetypes=True)
        self.assertEqual(fields["trigger"], DEFAULT_TRIGGER)
        self.assertEqual((fields["input"], fields["wiring"], fields["metadata"], fields["filetypes"], fields["body"]), ("", {}, {}, [], "Body"))

    def test_a_guide_that_takes_no_filetypes_has_no_such_field(self) -> None:
        self.assertNotIn("filetypes", guide_fields({"description": "x", "filetypes": ["*.a"]}, "", allow_filetypes=False))


class BrandKeysTest(unittest.TestCase):
    def test_brand_keys_are_the_keys_that_are_no_routing_list(self) -> None:
        wiring = {ROUTING_LISTS[0]: ["main"], "brandx": {"model": "small"}}
        keys = brand_keys_of(wiring)
        self.assertEqual(keys, {"brandx": {"model": "small"}})
        self.assertIsNot(keys["brandx"], wiring["brandx"])


class VisibleItemsTest(unittest.TestCase):
    def test_hidden_items_are_left_out_and_the_rest_come_in_name_order(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            for name in ("b.md", "a.md", ".hidden.md"):
                (Path(folder) / name).write_text("x")
            self.assertEqual([item.name for item in visible_items(Path(folder))], ["a.md", "b.md"])


if __name__ == "__main__":
    unittest.main()
