"""Tests of creating a module, in temporary folders only."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import WIRING_ENGINE_PARTS, LoadedModule, agent_module_folder, link_engine_parts, wire_temporary_profile, write_json
from baseline.features.creating.module import create_module as create_module_in_home
from baseline.file_names import ENGINE_ROOT, MODULE_FILE_NAME, MODULES_FOLDER_NAME, PROFILE_FILE_NAME, TEMPLATES_FOLDER_NAME
from baseline.features.modules.engine_version import read_engine_version
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX
from lib.names.names import BRAND_MODULE_PREFIX

# CONSTANTS ---------------------------------------------------------------- #

HOME_FOLDER = str(Path(tempfile.gettempdir()) / "no-home-of-a-test")

# HELPERS ---------------------------------------------------------------- #


def create_module(folder: str, name: str, profile_folder=None, engine_root: str = ENGINE_ROOT, home_folder: str = HOME_FOLDER):
    """Create a module with a home folder that no test reaches."""
    return create_module_in_home(folder, name, profile_folder, engine_root, home_folder=home_folder)


def read_json(path: Path) -> dict:
    """Read a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def tree_of(folder: Path) -> list:
    """List every path under a folder, relative and sorted."""
    return sorted(str(path.relative_to(folder)) for path in folder.rglob("*"))


# HELPERS - SHARED VALUES ---------------------------------------------------------------- #

# The first brand that the engine has an agent module for.
BRAND = sorted(path.name for path in (Path(ENGINE_ROOT) / MODULES_FOLDER_NAME).glob(f"{BRAND_MODULE_PREFIX}*"))[0][len(BRAND_MODULE_PREFIX):]

# CORE - CREATE MODULE TESTS ---------------------------------------------------------------- #


class CreateModuleTest(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name).resolve()

    def test_creates_the_files_and_the_starting_folders_of_the_template(self):
        folder = self.root / "recipes"
        result = create_module(str(folder), "recipes")
        self.assertEqual(result.problems, [])
        self.assertEqual(tree_of(folder), tree_of(Path(ENGINE_ROOT) / TEMPLATES_FOLDER_NAME / "module"))
        self.assertTrue(all((folder / name).is_dir() for name in ("audit", "content", "features")))

    def test_sets_the_label_and_the_engine_version(self):
        folder = self.root / "recipes"
        create_module(str(folder), "Recipes of the shop")
        module = read_json(folder / MODULE_FILE_NAME)
        self.assertEqual(module["name"], "Recipes of the shop")
        self.assertEqual(module["engine_version"], str(read_engine_version(ENGINE_ROOT)))
        self.assertEqual(list(module)[:2], ["name", "engine_version"])

    def test_a_module_inside_the_engine_gets_no_engine_version(self):
        engine = self.root / "engine"
        shutil.copytree(Path(ENGINE_ROOT) / TEMPLATES_FOLDER_NAME, engine / TEMPLATES_FOLDER_NAME)
        folder = engine / "modules" / "recipes"
        folder.parent.mkdir()
        self.assertEqual(create_module(str(folder), "recipes", engine_root=str(engine), home_folder=str(self.root)).problems, [])
        self.assertNotIn("engine_version", read_json(folder / MODULE_FILE_NAME))

    def test_a_created_module_adds_no_wiring_issue_when_a_profile_loads_it(self):
        folder = self.root / "modules" / "recipes"
        folder.parent.mkdir()
        self.assertEqual(create_module(str(folder), "recipes").problems, [])
        modules = [LoadedModule(folder), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(self.root / "wiring", BRAND, modules)
        self.assertEqual(wiring.result.issues.as_dicts(), [])

    def test_an_empty_existing_folder_is_filled(self):
        folder = self.root / "recipes"
        folder.mkdir()
        self.assertEqual(create_module(str(folder), "recipes").problems, [])
        self.assertTrue((folder / MODULE_FILE_NAME).is_file())

    def test_refusals_write_nothing(self):
        busy = self.root / "busy"
        busy.mkdir()
        (busy / "file.txt").write_text("x", encoding="utf-8")
        before = tree_of(self.root)
        cases = [
            create_module(str(busy), "recipes"),
            create_module(str(self.root / "missing" / "recipes"), "recipes"),
            create_module(str(busy / "file.txt"), "recipes"),
        ]
        for result in cases:
            self.assertTrue(result.problems)
        self.assertEqual(tree_of(self.root), before)

    def profile(self, **parts) -> Path:
        """Write the `profile.json` of a profile folder with the parts given and give the folder."""
        profile = self.root / "profile"
        write_json(profile / PROFILE_FILE_NAME, {"name": "shop", **parts})
        return profile

    def test_a_profile_with_no_load_order_gets_the_name_after_the_inherited_modules(self):
        profile = self.profile()
        folder = self.root / "modules" / "recipes"
        folder.parent.mkdir()
        result = create_module(str(folder), "Recipes of the shop", profile_folder=str(profile))
        self.assertEqual((result.problems, result.short_name), ([], "recipes"))
        data = read_json(profile / PROFILE_FILE_NAME)
        self.assertEqual((data["modules"], data["load_order"]), ({"recipes": "../modules/recipes"}, ["...", "recipes"]))

    def test_a_load_order_gets_the_name_last_and_the_rest_of_the_profile_is_kept(self):
        parts = {"modules": {"till": "../till"}, "load_order": ["till"], "configuration": {"till": {"enabled": False}}}
        profile = self.profile(**parts)
        self.assertEqual(create_module(str(self.root / "recipes"), "recipes", profile_folder=str(profile)).problems, [])
        expected = {"name": "shop", **parts, "modules": {"till": "../till", "recipes": "../recipes"}, "load_order": ["till", "recipes"]}
        self.assertEqual(read_json(profile / PROFILE_FILE_NAME), expected)

    def test_a_folder_inside_the_engine_is_written_in_the_engine_form(self):
        engine = link_engine_parts(self.root / "engine", (*WIRING_ENGINE_PARTS, TEMPLATES_FOLDER_NAME))
        (engine / "modules").mkdir()
        profile = self.profile()
        result = create_module(str(engine / "modules" / "recipes"), "recipes", str(profile), str(engine))
        self.assertEqual(result.problems, [])
        self.assertEqual(read_json(profile / PROFILE_FILE_NAME)["modules"], {"recipes": ENGINE_PATH_PREFIX + "modules/recipes"})

    def test_a_taken_name_a_folder_already_named_or_a_folder_with_no_name_in_it_writes_nothing(self):
        cases = (
            ("recipes", {"recipes": "../other"}, "recipes"),
            ("recipes", {"till": "../recipes"}, "till"),
            ("recipes", {"till": "~/recipes"}, "till"),
            ("___", {}, "___"),
        )
        for folder_name, modules, said in cases:
            with self.subTest(modules=modules, folder=folder_name):
                profile = self.profile(modules=modules)
                text = (profile / PROFILE_FILE_NAME).read_text(encoding="utf-8")
                folder = self.root / folder_name
                result = create_module(str(folder), "recipes", profile_folder=str(profile), home_folder=str(self.root))
                self.assertIn(said, " ".join(result.problems))
                self.assertFalse(folder.exists())
                self.assertEqual((profile / PROFILE_FILE_NAME).read_text(encoding="utf-8"), text)

    def test_an_unusable_or_missing_profile_file_is_a_problem(self):
        profile = self.root / "profile"
        profile.mkdir()
        folder = self.root / "a"
        for text in (None, "[1]", "{bad", json.dumps({"modules": [1]}), json.dumps({"load_order": {"a": 1}})):
            with self.subTest(text=text):
                if text is not None:
                    (profile / PROFILE_FILE_NAME).write_text(text, encoding="utf-8")
                self.assertTrue(create_module(str(folder), "recipes", profile_folder=str(profile)).problems)
                self.assertFalse(folder.exists())


if __name__ == "__main__":
    unittest.main()
