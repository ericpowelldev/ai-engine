"""Tests of the reading of an agent settings document."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lib.forms.settings_document import DOCUMENT_FILE_NAME, document_path, read_settings_document

# CORE - TESTS ---------------------------------------------------------------- #


class SettingsDocumentTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / DOCUMENT_FILE_NAME

    def read(self, document):
        """Write a document and read it back."""
        self.path.write_text(document if isinstance(document, str) else json.dumps(document), encoding="utf-8")
        return read_settings_document(self.path)

    def test_a_document_gives_its_groups_with_an_empty_replace_where_none_is_given(self) -> None:
        found = self.read({"enforce": [{"why": "Open.", "settings": {"a": [1]}}, {"why": "Only.", "settings": {"b": [2]}, "replace": ["b"]}], "ignore": [{"why": "Its own.", "patterns": ["c.*"]}]})
        self.assertEqual(found.problems, [])
        self.assertEqual([group["replace"] for group in found.enforce], [[], ["b"]])
        self.assertEqual(found.ignore, [{"why": "Its own.", "patterns": ["c.*"]}])

    def test_no_file_is_no_document_and_a_document_without_groups_has_none(self) -> None:
        self.assertIsNone(read_settings_document(self.path))
        found = self.read({})
        self.assertEqual((found.enforce, found.ignore, found.problems), ([], [], []))

    def test_a_group_with_a_problem_is_left_out_and_the_others_stay(self) -> None:
        document = {
            "enforce": [
                {"why": "Good.", "settings": {"a": 1}},
                "plain text",
                {"why": "", "settings": {}},
                {"why": "No settings.", "settings": []},
                {"why": "Replace.", "settings": {}, "replace": "a.b"},
                {"why": "Replace.", "settings": {}, "replace": ["a..b"]},
            ],
            "ignore": [
                {"why": "Good.", "patterns": ["x"]},
                {"why": "No patterns.", "patterns": []},
                {"why": "Items.", "patterns": ["x", ""]},
                {"patterns": ["x"]},
            ],
        }
        found = self.read(document)
        self.assertEqual(([group["why"] for group in found.enforce], [group["why"] for group in found.ignore]), (["Good."], ["Good."]))
        self.assertEqual(
            found.problems,
            [
                "enforce group at position 2: a group must be an object",
                "enforce group at position 3: why must be a text with something in it",
                "enforce group at position 4: settings must be an object",
                "enforce group at position 5: replace must be a list of dotted paths",
                "enforce group at position 6: replace must be a list of dotted paths",
                "ignore group at position 2: patterns must be a list of text with at least one item",
                "ignore group at position 3: patterns must be a list of text with at least one item",
                "ignore group at position 4: why must be a text with something in it",
            ],
        )

    def test_groups_that_are_no_list_and_a_file_that_is_no_object_are_problems(self) -> None:
        self.assertEqual(self.read({"enforce": {}, "ignore": "x"}).problems, ["enforce must be a list", "ignore must be a list"])
        for text in ("{", "[]"):
            with self.subTest(text=text):
                found = self.read(text)
                self.assertEqual((found.enforce, len(found.problems)), ([], 1))

    def test_the_path_of_a_document_is_in_the_brand_folder_of_the_module_wiring(self) -> None:
        path = document_path("/m", "wiring", "brandx")
        self.assertEqual(path, Path("/m") / "wiring" / "brandx" / DOCUMENT_FILE_NAME)


if __name__ == "__main__":
    unittest.main()
