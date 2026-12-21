"""Tests of creating a module, in temporary folders only."""

# IMPORTS ---------------------------------------------------------------- #

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import WIRING_ENGINE_PARTS, LoadedModule, agent_module_folder, link_engine_parts, wire_temporary_profile
from baseline.creating.module import create_module
from baseline.file_names import ENGINE_ROOT, LOAD_ORDER_FILE_NAME, MODULE_FILE_NAME, MODULES_FOLDER_NAME, TEMPLATES_FOLDER_NAME
from baseline.modules.engine_version import read_engine_version
from baseline.profiles.profile_file import ENGINE_PATH_PREFIX
from lib.audits.brand_words import BRAND_MODULE_PREFIX

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_MODULE = "baseline.scripts.create_module"
TIMEOUT_SECONDS = 60

# HELPERS ---------------------------------------------------------------- #


def read_json(path: Path) -> dict:
    """Read a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def tree_of(folder: Path) -> list:
    """List every path under a folder, relative and sorted."""
    return sorted(str(path.relative_to(folder)) for path in folder.rglob("*"))


# VARIABLES ---------------------------------------------------------------- #

# The first brand that the engine has an agent module for.
BRAND = sorted(path.name for path in (Path(ENGINE_ROOT) / MODULES_FOLDER_NAME).glob(f"{BRAND_MODULE_PREFIX}*"))[0][len(BRAND_MODULE_PREFIX):]

# CORE - CREATE MODULE TESTS ---------------------------------------------------------------- #


class CreateModuleTest(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name).resolve()

    def test_creates_the_files_and_the_folders(self):
        folder = self.root / "recipes"
        result = create_module(str(folder), "recipes")
        self.assertEqual(result.problems, [])
        for part in ("README.md", "MAINTENANCE.md", MODULE_FILE_NAME):
            self.assertTrue((folder / part).is_file(), part)
        for part in ("content", "procedures", "wiring/shared"):
            self.assertTrue((folder / part).is_dir(), part)
        self.assertEqual(json.loads((folder / "audit" / "items.json").read_text(encoding="utf-8")), [])

    def test_sets_the_label_and_the_engine_version(self):
        folder = self.root / "recipes"
        create_module(str(folder), "Recipes of the shop")
        module = read_json(folder / MODULE_FILE_NAME)
        self.assertEqual(module["name"], "Recipes of the shop")
        self.assertEqual(module["engine_version"], str(read_engine_version(ENGINE_ROOT)))
        self.assertEqual(list(module), ["name", "engine_version", "options", "content_types", "scripts"])

    def test_a_created_module_adds_no_wiring_issue_when_a_profile_loads_it(self):
        folder = self.root / "modules" / "recipes"
        folder.parent.mkdir()
        self.assertEqual(create_module(str(folder), "recipes").problems, [])
        modules = [LoadedModule(folder), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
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

    def test_adds_one_entry_by_path_to_a_new_load_order(self):
        profile = self.root / "profile"
        profile.mkdir()
        folder = self.root / "modules" / "recipes"
        folder.parent.mkdir()
        result = create_module(str(folder), "recipes", profile_folder=str(profile))
        self.assertEqual(result.problems, [])
        self.assertEqual(result.entry, {"path": "../modules/recipes"})
        self.assertEqual(read_json(profile / LOAD_ORDER_FILE_NAME)["modules"], [result.entry])

    def test_a_folder_inside_the_engine_is_written_in_the_engine_form(self):
        engine = link_engine_parts(self.root / "engine", (*WIRING_ENGINE_PARTS, TEMPLATES_FOLDER_NAME))
        (engine / "modules").mkdir()
        profile = self.root / "profile"
        profile.mkdir()
        result = create_module(str(engine / "modules" / "recipes"), "recipes", str(profile), str(engine))
        self.assertEqual(result.problems, [])
        self.assertEqual(result.entry, {"path": ENGINE_PATH_PREFIX + "modules/recipes"})

    def test_keeps_the_other_content_of_a_load_order(self):
        profile = self.root / "profile"
        profile.mkdir()
        existing = {"inherit": False, "modules": [{"path": "/x/till", "enabled": False}]}
        (profile / LOAD_ORDER_FILE_NAME).write_text(json.dumps(existing), encoding="utf-8")
        create_module(str(self.root / "recipes"), "recipes", profile_folder=str(profile))
        data = read_json(profile / LOAD_ORDER_FILE_NAME)
        self.assertEqual(data["inherit"], False)
        self.assertEqual(data["modules"][0], existing["modules"][0])
        self.assertEqual(data["modules"][1], {"path": "../recipes"})

    def test_an_entry_that_already_reaches_the_folder_writes_nothing(self):
        profile = self.root / "profile"
        profile.mkdir()
        text = json.dumps({"modules": [{"path": "../recipes"}]})
        (profile / LOAD_ORDER_FILE_NAME).write_text(text, encoding="utf-8")
        folder = self.root / "recipes"
        result = create_module(str(folder), "recipes", profile_folder=str(profile))
        self.assertTrue(result.problems)
        self.assertFalse(folder.exists())
        self.assertEqual((profile / LOAD_ORDER_FILE_NAME).read_text(encoding="utf-8"), text)

    def test_an_entry_with_the_same_label_does_not_refuse(self):
        profile = self.root / "profile"
        profile.mkdir()
        other = self.root / "other"
        other.mkdir()
        (other / MODULE_FILE_NAME).write_text(json.dumps({"name": "recipes"}), encoding="utf-8")
        (profile / LOAD_ORDER_FILE_NAME).write_text(json.dumps({"modules": [{"path": "../other"}]}), encoding="utf-8")
        result = create_module(str(self.root / "recipes"), "recipes", profile_folder=str(profile))
        self.assertEqual(result.problems, [])
        self.assertEqual(len(read_json(profile / LOAD_ORDER_FILE_NAME)["modules"]), 2)

    def test_an_unusable_load_order_or_profile_is_a_problem(self):
        profile = self.root / "profile"
        profile.mkdir()
        (profile / LOAD_ORDER_FILE_NAME).write_text("[1]", encoding="utf-8")
        self.assertTrue(create_module(str(self.root / "a"), "recipes", profile_folder=str(profile)).problems)
        (profile / LOAD_ORDER_FILE_NAME).write_text("{bad", encoding="utf-8")
        self.assertTrue(create_module(str(self.root / "a"), "recipes", profile_folder=str(profile)).problems)
        self.assertTrue(create_module(str(self.root / "a"), "recipes", profile_folder=str(self.root / "none")).problems)
        self.assertFalse((self.root / "a").exists())


class CreateModuleScriptTest(unittest.TestCase):
    def run_script(self, *arguments):
        return subprocess.run(
            [sys.executable, "-m", SCRIPT_MODULE, *arguments],
            cwd=str(ENGINE_ROOT), capture_output=True, text=True, timeout=TIMEOUT_SECONDS,
        )

    def test_creates_the_module_and_prints_the_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "profile").mkdir()
            done = self.run_script("--folder", str(root / "recipes"), "--name", "recipes", "--profile", str(root / "profile"))
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("path ../recipes", done.stdout)
            self.assertTrue((root / "recipes" / MODULE_FILE_NAME).is_file())

    def test_a_call_without_the_folder_flag_fails_and_names_it(self):
        done = self.run_script("--name", "recipes")
        self.assertNotEqual(done.returncode, 0)
        self.assertRegex(done.stderr, r"required:.*--folder")

    def test_a_call_without_the_name_flag_fails_and_names_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            done = self.run_script("--folder", str(Path(temporary) / "recipes"))
        self.assertNotEqual(done.returncode, 0)
        self.assertRegex(done.stderr, r"required:.*--name")

    def test_exits_1_with_the_problem(self):
        with tempfile.TemporaryDirectory() as temporary:
            done = self.run_script("--folder", str(Path(temporary) / "no" / "recipes"), "--name", "recipes")
            self.assertEqual(done.returncode, 1)
            self.assertIn("does not exist", done.stderr)


if __name__ == "__main__":
    unittest.main()
