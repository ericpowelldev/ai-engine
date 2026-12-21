"""Tests of the neutral parts of settings documents: reading a document, filling env placeholders, and merging settings entries."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

SHARED_FOLDER = Path(__file__).resolve().parents[3] / "wiring" / "shared"

# HELPERS ---------------------------------------------------------------- #


def shared_file(name: str):
    """Load one file of the neutral wiring by its path, writing no bytecode into the module's folder."""
    spec = importlib.util.spec_from_file_location(f"content_type_settings_{name}", SHARED_FOLDER / f"{name}.py")
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


# VARIABLES ---------------------------------------------------------------- #

DOCUMENT = shared_file("settings_document")
ENVS = shared_file("env_placeholders")
MERGE = shared_file("merge")

# CORE - TESTS ---------------------------------------------------------------- #


class SettingsDocumentTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / DOCUMENT.DOCUMENT_FILE_NAME

    def read(self, document):
        """Write a document and read it back."""
        self.path.write_text(document if isinstance(document, str) else json.dumps(document), encoding="utf-8")
        return DOCUMENT.read_settings_document(self.path)

    def test_a_document_gives_its_groups_with_an_empty_replace_where_none_is_given(self) -> None:
        found = self.read({"enforce": [{"why": "Open.", "settings": {"a": [1]}}, {"why": "Only.", "settings": {"b": [2]}, "replace": ["b"]}], "ignore": [{"why": "Its own.", "patterns": ["c.*"]}]})
        self.assertEqual(found.problems, [])
        self.assertEqual([group["replace"] for group in found.enforce], [[], ["b"]])
        self.assertEqual(found.ignore, [{"why": "Its own.", "patterns": ["c.*"]}])

    def test_no_file_is_no_document_and_a_document_without_groups_has_none(self) -> None:
        self.assertIsNone(DOCUMENT.read_settings_document(self.path))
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


class EnvPlaceholdersTest(unittest.TestCase):
    def test_each_placeholder_is_filled_at_any_depth_and_one_that_cannot_be_filled_stays_with_a_problem(self) -> None:
        problems = []
        settings = {"paths": ["{{ENV:SHOP}}/labels", "{{ENV:MISSING}}"], "token": "{{ENV:KEY}}", "count": 3}
        filled = ENVS.fill_envs(settings, {"SHOP": "/shop"}, lambda name: name == "KEY", problems)
        self.assertEqual(filled, {"paths": ["/shop/labels", "{{ENV:MISSING}}"], "token": "{{ENV:KEY}}", "count": 3})
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("MISSING" in problem for problem in problems))
        self.assertTrue(any("KEY" in problem and "secret" in problem for problem in problems))
        self.assertEqual(settings["paths"][0], "{{ENV:SHOP}}/labels")


class MergeEntriesTest(unittest.TestCase):
    def test_entries_merge_in_order_with_lists_joined_and_a_replace_setting_its_list_whole(self) -> None:
        entries = [({"a": {"allow": ["x", "y"], "deny": ["p"]}, "b": 1}, []), ({"a": {"allow": ["y", "z"], "deny": ["q"]}, "b": 2}, ["a.deny"]), ({"c": True}, ["c.missing"])]
        self.assertEqual(MERGE.merge_entries(entries), {"a": {"allow": ["x", "y", "z"], "deny": ["q"]}, "b": 2, "c": True})


if __name__ == "__main__":
    unittest.main()
