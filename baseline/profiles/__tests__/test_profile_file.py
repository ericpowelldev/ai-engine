"""Tests of reading one `profile.json`."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.issues.issues import Issues
from baseline.profiles.profile_file import default_profile_name, read_profile_file, resolve_path

# HELPERS ---------------------------------------------------------------- #


def messages(issues: Issues) -> str:
    """Join the messages of the issues for searching."""
    return "\n".join(item.message for item in issues)


# CORE - PROFILE FILE TESTS ---------------------------------------------------------------- #


class ReadProfileFileTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = os.path.abspath(self._temp.name)
        self.home = os.path.join(self.root, "home")
        self.issues = Issues()

    def make(self, relative: str, text: Optional[str]) -> str:
        folder = Path(self.root) / relative
        folder.mkdir(parents=True, exist_ok=True)
        if text is not None:
            (folder / "profile.json").write_text(text, encoding="utf-8")
        return str(folder)

    def read(self, folder: str):
        return read_profile_file(folder, self.home, self.issues)

    def test_reads_every_part(self) -> None:
        folder = self.make("bakery", json.dumps({"name": "shop", "description": "Daily.", "brands": ["brandx", "brandy"], "extends": "../base"}))
        profile = self.read(folder)
        self.assertEqual((profile.name, profile.description, profile.brands), ("shop", "Daily.", ["brandx", "brandy"]))
        self.assertEqual(profile.extends, os.path.join(self.root, "base"))
        self.assertEqual(len(self.issues), 0)

    def test_name_falls_back_to_the_folder(self) -> None:
        self.assertEqual(self.read(self.make("bakery", "{}")).name, "bakery")

    def test_name_of_a_profile_folder_in_a_project_is_the_project(self) -> None:
        self.assertEqual(self.read(self.make("cakes/.profile", "{}")).name, "cakes")
        self.assertEqual(default_profile_name(os.path.join(self.root, "cakes", ".profile")), "cakes")

    def test_missing_parts_take_their_defaults(self) -> None:
        profile = self.read(self.make("bakery", "{}"))
        self.assertEqual((profile.description, profile.brands, profile.extends), ("", [], None))

    def test_extends_resolves_absolute_and_home_paths(self) -> None:
        absolute = os.path.join(self.root, "elsewhere")
        profile = self.read(self.make("a", json.dumps({"extends": absolute})))
        self.assertEqual(profile.extends, absolute)
        profile = self.read(self.make("b", json.dumps({"extends": "~/profiles/x"})))
        self.assertEqual(profile.extends, os.path.join(self.home, "profiles", "x"))

    def test_a_missing_file_is_an_issue(self) -> None:
        self.assertIsNone(self.read(self.make("bare", None)))
        self.assertIn("missing", messages(self.issues))

    def test_bad_json_and_non_object_are_issues(self) -> None:
        self.assertIsNone(self.read(self.make("a", "{oops")))
        self.assertIsNone(self.read(self.make("b", "[1]")))
        self.assertEqual(len(self.issues), 2)

    def test_wrongly_typed_parts_are_reported_and_ignored(self) -> None:
        folder = self.make("a", json.dumps({"name": 3, "description": [], "brands": "brandx", "extends": 5}))
        profile = self.read(folder)
        self.assertEqual((profile.name, profile.description, profile.brands, profile.extends), ("a", "", [], None))
        self.assertEqual(len(self.issues), 4)

    def test_brands_drop_bad_items_and_repeats(self) -> None:
        profile = self.read(self.make("a", json.dumps({"brands": ["brandx", "brandx", "", 4, "brandy"]})))
        self.assertEqual(profile.brands, ["brandx", "brandy"])
        self.assertEqual(len(self.issues), 2)


class ResolvePathTest(unittest.TestCase):
    def test_home_relative_and_absolute(self) -> None:
        self.assertEqual(resolve_path("~", "/base", "/a-home"), "/a-home")
        self.assertEqual(resolve_path("~/a/b", "/base", "/a-home"), "/a-home/a/b")
        self.assertEqual(resolve_path("../c", "/base/d", "/a-home"), "/base/c")
        self.assertEqual(resolve_path("/abs/p", "/base", "/a-home"), "/abs/p")

    def test_symlinks_are_kept(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            real = os.path.join(temp, "real")
            link = os.path.join(temp, "link")
            os.mkdir(real)
            os.symlink(real, link)
            self.assertEqual(resolve_path("x", link, temp), os.path.join(link, "x"))


if __name__ == "__main__":
    unittest.main()
