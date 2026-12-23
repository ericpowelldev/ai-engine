"""Tests of reading a document from a file and of the problems of routing fields."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from types import MappingProxyType
from pathlib import Path

from lib.documents.documents import read_document, read_json_document
from lib.documents.routing import count_limit, filetype_problem, filetypes_problem, wiring_problem

# CONSTANTS ---------------------------------------------------------------- #

LISTS = ("first_list", "second_list")

# CORE - DOCUMENTS TESTS ---------------------------------------------------------------- #


class ReadDocumentTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.folder = Path(self._temp.name)

    def test_a_markdown_file_gives_its_frontmatter_and_body(self) -> None:
        path = self.folder / "a.md"
        path.write_text("\ufeff---\nk: v\n---\ntext\n", encoding="utf-8")
        self.assertEqual(read_document(path), ({"k": "v"}, "text", None))

    def test_a_missing_file_is_a_problem(self) -> None:
        group, body, problem = read_document(self.folder / "none.md")
        self.assertIsNone(group)
        self.assertEqual(body, "")
        self.assertIn("cannot read", problem)

    def test_bytes_that_are_not_text_are_a_problem(self) -> None:
        path = self.folder / "bad.md"
        path.write_bytes(b"\xff\xfe\x00bad\x80")
        self.assertIn("cannot read", read_document(path)[2])

    def test_a_json_file_gives_its_value(self) -> None:
        path = self.folder / "a.json"
        path.write_text('{"a": [1]}', encoding="utf-8")
        self.assertEqual(read_json_document(path), ({"a": [1]}, None))

    def test_a_json_file_that_is_missing_or_broken_is_a_problem(self) -> None:
        broken = self.folder / "b.json"
        broken.write_text("{", encoding="utf-8")
        for path in (broken, self.folder / "none.json"):
            with self.subTest(path=path.name):
                value, problem = read_json_document(path)
                self.assertIsNone(value)
                self.assertIn("cannot read", problem)


class WiringProblemTest(unittest.TestCase):
    def test_a_good_group_has_no_problem(self) -> None:
        self.assertIsNone(wiring_problem({"first_list": ["a"], "brand": {"x": 1}}, LISTS))
        self.assertIsNone(wiring_problem({}, LISTS))

    def test_a_wiring_that_is_not_a_group_is_a_problem(self) -> None:
        for value in ([], "text", None, 3):
            with self.subTest(value=value):
                self.assertIn("must be a group", wiring_problem(value, LISTS))

    def test_a_list_must_hold_only_text(self) -> None:
        for value in ("a", [1], ["a", 2], {"a": 1}):
            with self.subTest(value=value):
                self.assertIn("list of text", wiring_problem({"first_list": value}, LISTS))

    def test_another_key_must_be_a_group_for_one_brand(self) -> None:
        self.assertIn("group for one brand", wiring_problem({"brand": ["a"]}, LISTS))

    def test_a_brand_group_must_be_named_as_a_path_name(self) -> None:
        self.assertIn("is no brand's name", wiring_problem({"Bad Name": {"x": 1}}, LISTS))

    def test_a_list_of_other_scopes_does_not_apply(self) -> None:
        self.assertIn("does not apply", wiring_problem({"second_list": ["a"]}, ("first_list",), LISTS))
        self.assertIsNone(wiring_problem({"second_list": ["a"]}, LISTS, LISTS))


class FiletypeProblemTest(unittest.TestCase):
    def test_a_plain_pattern_has_no_problem(self) -> None:
        for pattern in ("*.py", "src/**/*.ts", "docs/readme.md"):
            with self.subTest(pattern=pattern):
                self.assertIsNone(filetype_problem(pattern))

    def test_a_brace_is_a_problem(self) -> None:
        self.assertIn("brace", filetype_problem("*.{js,ts}"))

    def test_a_pattern_that_starts_in_the_current_folder_is_a_problem(self) -> None:
        self.assertIn("relative to the project folder", filetype_problem("./src/*.py"))


class CountLimitTest(unittest.TestCase):
    def test_a_whole_number_is_the_limit(self) -> None:
        self.assertEqual(7, count_limit({"size": 7}, "size"))

    def test_a_read_only_mapping_is_read(self) -> None:
        self.assertEqual(7, count_limit(MappingProxyType({"size": 7}), "size"))

    def test_anything_else_means_no_limit(self) -> None:
        for limits in ({}, {"size": True}, {"size": 1.5}, {"size": "7"}, [], None):
            with self.subTest(limits=limits):
                self.assertIsNone(count_limit(limits, "size"))


class FiletypesProblemTest(unittest.TestCase):
    def test_a_list_of_plain_patterns_has_no_problem(self) -> None:
        self.assertIsNone(filetypes_problem(["*.py", "src/**/*.ts"]))
        self.assertIsNone(filetypes_problem([]))

    def test_a_value_that_is_no_list_of_text_is_a_problem(self) -> None:
        for value in ("*.py", [""], [1], None):
            with self.subTest(value=value):
                self.assertIn("list of text", filetypes_problem(value))

    def test_a_pattern_that_can_never_match_is_a_problem(self) -> None:
        self.assertIn("brace", filetypes_problem(["*.{js,ts}"]))


if __name__ == "__main__":
    unittest.main()
