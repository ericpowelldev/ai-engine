"""Tests of reading one `profile.json`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.features.issues.issues import Issues
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX, default_profile_name, in_profile_order, path_text, read_profile_file, resolve_path
from lib.__tests__.links import make_link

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
        self.issues = Issues()

    def make(self, relative: str, text: Optional[str]) -> str:
        """Make a profile folder, with its profile file when text is given."""
        folder = Path(self.root) / relative
        folder.mkdir(parents=True, exist_ok=True)
        if text is not None:
            (folder / "profile.json").write_text(text, encoding="utf-8")
        return str(folder)

    def read(self, folder: str):
        """Read the profile file of a folder."""
        return read_profile_file(folder, self.issues)

    def test_reads_every_part_as_stated(self) -> None:
        parts = {"name": "shop", "description": "Daily.", "extends": "../base", "modules": {"till": "../till"}, "load_order": ["till"], "limits": {"general": {"body": 5}}, "configuration": {"till": {"enabled": False}}}
        folder = self.make("bakery", json.dumps(parts))
        profile = self.read(folder)
        self.assertEqual({key: getattr(profile, key) for key in parts}, parts)
        self.assertEqual(profile.file, os.path.join(folder, "profile.json"))
        self.assertEqual(len(self.issues), 0)

    def test_name_falls_back_to_the_folder(self) -> None:
        self.assertEqual(self.read(self.make("bakery", "{}")).name, "bakery")

    def test_name_of_a_profile_folder_in_a_project_is_the_project(self) -> None:
        self.assertEqual(self.read(self.make("cakes/.profile", "{}")).name, "cakes")
        self.assertEqual(default_profile_name(os.path.join(self.root, "cakes", ".profile")), "cakes")

    def test_missing_parts_take_their_defaults(self) -> None:
        profile = self.read(self.make("bakery", "{}"))
        self.assertEqual((profile.description, profile.extends, profile.modules, profile.load_order, profile.limits, profile.configuration), ("", None, {}, [], {}, {}))

    def test_a_missing_file_is_an_issue(self) -> None:
        self.assertIsNone(self.read(self.make("bare", None)))
        self.assertIn("missing", messages(self.issues))

    def test_bad_json_and_non_object_are_issues(self) -> None:
        self.assertIsNone(self.read(self.make("a", "{oops")))
        self.assertIsNone(self.read(self.make("b", "[1]")))
        self.assertEqual(len(self.issues), 2)

    def test_wrongly_typed_parts_and_unknown_fields_are_reported_and_ignored(self) -> None:
        folder = self.make("a", json.dumps({"name": 3, "description": [], "extends": 5, "modules": [], "load_order": {}, "limits": [], "configuration": "x", "inherits": True}))
        profile = self.read(folder)
        self.assertEqual((profile.name, profile.description, profile.extends), ("a", "", None))
        self.assertEqual((profile.modules, profile.load_order, profile.limits, profile.configuration), ({}, [], {}, {}))
        self.assertEqual(len(self.issues), 8)


class ProfileOrderTest(unittest.TestCase):
    def test_the_parts_come_in_the_order_of_a_profile_and_any_other_last(self) -> None:
        self.assertEqual(list(in_profile_order({"own": 1, "load_order": [], "extends": "x", "name": "a"})), ["name", "extends", "load_order", "own"])


class ResolvePathTest(unittest.TestCase):
    def test_home_relative_and_absolute(self) -> None:
        base, home, engine = (os.path.abspath(path) for path in ("/base", "/a-home", "/engine"))
        self.assertEqual(resolve_path("~", base, home, engine), home)
        self.assertEqual(resolve_path("~/a/b", base, home, engine), os.path.join(home, "a", "b"))
        self.assertEqual(resolve_path("../c", os.path.join(base, "d"), home, engine), os.path.join(base, "c"))
        self.assertEqual(resolve_path(os.path.abspath("/abs/p"), base, home, engine), os.path.abspath("/abs/p"))

    def test_the_engine_form_resolves_from_the_engines_folder(self) -> None:
        expected = os.path.abspath(os.path.join("/engine", "modules", "x"))
        self.assertEqual(resolve_path(f"{ENGINE_PATH_PREFIX}modules/x", "/base", "/a-home", "/engine"), expected)
        self.assertEqual(resolve_path(f"{ENGINE_PATH_PREFIX}/modules/x", "/base", "/a-home", "/engine"), expected)

    def test_a_text_that_only_starts_like_the_engine_form_is_relative(self) -> None:
        text = ENGINE_PATH_PREFIX.rstrip(":") + "s/x"
        self.assertEqual(resolve_path(text, "/base", "/a-home", "/engine"), os.path.abspath(os.path.join("/base", text)))

    def test_symlinks_are_kept(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            real = os.path.join(temp, "real")
            link = os.path.join(temp, "link")
            os.mkdir(real)
            make_link(real, link)
            self.assertEqual(resolve_path("x", link, temp, temp), os.path.join(link, "x"))


class PathTextTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = os.path.realpath(temporary.name)
        self.engine = os.path.join(self.root, "engine")
        self.base = os.path.join(self.root, "process", "profiles", "shop")
        for folder in (os.path.join(self.engine, "modules", "notes"), os.path.join(self.root, "process", "modules", "seeds"), self.base):
            os.makedirs(folder)

    def test_a_folder_inside_the_engine_is_written_in_the_engine_form_and_resolves_back(self) -> None:
        folder = os.path.join(self.engine, "modules", "notes")
        text = path_text(folder, self.base, self.engine)
        self.assertEqual(text, f"{ENGINE_PATH_PREFIX}modules/notes")
        self.assertEqual(resolve_path(text, self.base, self.root, self.engine), folder)

    def test_a_folder_outside_the_engine_is_written_relative_to_the_base_and_resolves_back(self) -> None:
        folder = os.path.join(self.root, "process", "modules", "seeds")
        text = path_text(folder, self.base, self.engine)
        self.assertEqual(text, "../../modules/seeds")
        self.assertEqual(resolve_path(text, self.base, self.root, self.engine), folder)

    def test_a_folder_reached_through_a_linked_part_of_the_engine_is_in_the_engine_form(self) -> None:
        linked_engine = os.path.join(self.root, "linked-engine")
        os.makedirs(linked_engine)
        make_link(os.path.join(self.engine, "modules"), os.path.join(linked_engine, "modules"))
        self.assertEqual(path_text(os.path.join(linked_engine, "modules", "notes"), self.base, linked_engine), f"{ENGINE_PATH_PREFIX}modules/notes")


if __name__ == "__main__":
    unittest.main()
