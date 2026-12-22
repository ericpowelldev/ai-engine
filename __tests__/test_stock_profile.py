"""Tests of the engine's own profile as it is on disk: it resolves with no issue, names no brand, extends nothing, loads every module that its load order enables from the engine's modules folder in that order, skips the ones it disables, lists every module of the modules folder once, and its settings name only items that the loaded modules bring."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import tempfile
import unittest
from typing import List

from baseline.contributions.procedures import gather_procedures
from baseline.file_names import ENGINE_ROOT, ENVS_FILE_NAME, LOAD_ORDER_FILE_NAME, MODULES_FOLDER_NAME, STOCK_PROFILE_FOLDER, STOCK_PROFILE_FOLDER_NAME
from baseline.issues.issues import Issues
from baseline.modules.engine_version import read_engine_version
from baseline.profiles.brands import brands_of_profile
from baseline.profiles.profile_file import ENGINE_PATH_PREFIX
from baseline.profiles.resolve import REASON_OFF, resolve_profile
from lib.forms.worker_tiers import WORKER_TIERS

# CONSTANTS ---------------------------------------------------------------- #

BUDGETS_MODULE = "content-budgets"
GLOSSARY_MODULE = "content-type-glossary"
WORKER_CONTROLS_MODULE = "worker-controls"

# HELPERS ---------------------------------------------------------------- #


def load_order_entries() -> List[dict]:
    """Read the entries of the engine's own load order file."""
    with open(os.path.join(STOCK_PROFILE_FOLDER, LOAD_ORDER_FILE_NAME), encoding="utf-8") as file:
        return json.load(file)["modules"]


def module_folder_names(enabled: bool) -> List[str]:
    """List, in file order, the folder names of the entries that the load order enables or disables."""
    return [os.path.basename(entry["path"]) for entry in load_order_entries() if entry.get("enabled", True) is enabled]


# CORE - STOCK PROFILE TESTS ---------------------------------------------------------------- #


class StockProfileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        home = tempfile.TemporaryDirectory()
        cls.addClassCleanup(home.cleanup)
        cls.issues = Issues()
        cls.resolved = resolve_profile(STOCK_PROFILE_FOLDER, None, STOCK_PROFILE_FOLDER, home.name, str(ENGINE_ROOT), read_engine_version(ENGINE_ROOT), cls.issues, environ={})
        cls.loaded = {os.path.basename(module.folder): module for module in cls.resolved.modules}

    def test_the_real_files_resolve_with_no_issue_and_skip_only_the_modules_marked_off(self) -> None:
        self.assertEqual([], self.issues.as_dicts())
        self.assertEqual([(name, REASON_OFF) for name in module_folder_names(False)], [(os.path.basename(entry.path), entry.reason) for entry in self.resolved.skipped])

    def test_every_entry_states_its_path_in_the_engine_form(self) -> None:
        entries = load_order_entries()
        self.assertTrue(entries)
        for entry in entries:
            self.assertTrue(entry["path"].startswith(ENGINE_PATH_PREFIX + MODULES_FOLDER_NAME + "/"), entry["path"])
            self.assertNotIn("name", entry)

    def test_the_envs_file_holds_no_settings_of_a_module(self) -> None:
        with open(os.path.join(STOCK_PROFILE_FOLDER, ENVS_FILE_NAME), encoding="utf-8") as file:
            config = json.load(file)
        self.assertNotIn("modules", config)

    def test_it_is_named_by_its_folder_is_launched_for_no_brand_and_extends_nothing(self) -> None:
        profile = self.resolved.profile
        self.assertEqual(STOCK_PROFILE_FOLDER_NAME, profile.name)
        self.assertTrue(profile.description)
        self.assertEqual([], brands_of_profile(STOCK_PROFILE_FOLDER, os.path.expanduser("~"), ENGINE_ROOT))
        self.assertIsNone(profile.extends)
        self.assertEqual([STOCK_PROFILE_FOLDER], [link.folder for link in self.resolved.chain])

    def test_it_loads_every_stock_module_in_its_order_from_the_engine_modules_folder(self) -> None:
        self.assertEqual(module_folder_names(True), [os.path.basename(module.folder) for module in self.resolved.modules])
        for module in self.resolved.modules:
            self.assertEqual(os.path.join(ENGINE_ROOT, MODULES_FOLDER_NAME, os.path.basename(module.folder)), os.path.normpath(module.folder))

    def test_every_folder_of_the_modules_folder_is_listed_once(self) -> None:
        modules_folder = os.path.join(ENGINE_ROOT, MODULES_FOLDER_NAME)
        folders = sorted(name for name in os.listdir(modules_folder) if os.path.isdir(os.path.join(modules_folder, name)))
        self.assertEqual(folders, sorted(module_folder_names(True) + module_folder_names(False)))

    def test_the_exempt_procedures_are_procedures_that_the_loaded_modules_bring(self) -> None:
        procedures = gather_procedures(self.resolved.modules, Issues())
        exempt = self.loaded[BUDGETS_MODULE].settings["exempt_procedures"]
        self.assertTrue(exempt)
        self.assertEqual([], [name for name in exempt if name not in procedures])

    def test_the_content_type_that_the_glossary_checks_see_pointers_against_is_declared(self) -> None:
        declared = {content_type["name"] for module in self.resolved.modules for content_type in module.declaration.content_types}
        self.assertIn(self.loaded[GLOSSARY_MODULE].settings["see_content_type"], declared)

    def test_each_tier_carries_content_types_that_the_loaded_modules_declare(self) -> None:
        declared = {content_type["name"] for module in self.resolved.modules for content_type in module.declaration.content_types}
        carried = self.loaded[WORKER_CONTROLS_MODULE].settings["tier_content_types"]
        self.assertEqual(list(WORKER_TIERS), list(carried))
        for tier, content_types in carried.items():
            self.assertTrue(content_types, tier)
            self.assertEqual([], [name for name in content_types if name not in declared], tier)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
