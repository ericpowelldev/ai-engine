"""Tests of the engine's own profile as it is on disk: it resolves with no issue, names no brand, extends nothing, names the baseline and every module of the modules folder, lists each of those modules once in its load order, loads the baseline and then the enabled ones in that order, skips the disabled ones, and its settings name only items that the loaded modules bring."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import tempfile
import unittest
from typing import Dict, List

from baseline.file_names import BASELINE_FOLDER_NAME, ENGINE_ROOT, MODULES_FOLDER_NAME, PROFILE_FILE_NAME, STOCK_PROFILE_FOLDER, STOCK_PROFILE_FOLDER_NAME
from baseline.features.issues.issues import Issues
from baseline.features.content.gather import gather_content
from baseline.features.modules.engine_version import read_engine_version
from baseline.features.profiles.brands import brands_of_profile
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX
from baseline.features.profiles.resolve import REASON_OFF, resolve_profile
from lib.forms.worker_tiers import WORKER_TIERS

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_MODULE = "content"
WORKERS_MODULE = "workers"

# What sets the name of a stock module apart from the name of an architect's.
STOCK_NAME_PREFIX = "engine-"

# HELPERS ---------------------------------------------------------------- #


def stock_profile() -> dict:
    """Read the engine's own profile file."""
    with open(os.path.join(STOCK_PROFILE_FOLDER, PROFILE_FILE_NAME), encoding="utf-8") as file:
        return json.load(file)


def module_folders() -> List[str]:
    """List the names of the folders of the engine's modules folder."""
    modules_folder = os.path.join(ENGINE_ROOT, MODULES_FOLDER_NAME)
    return sorted(name for name in os.listdir(modules_folder) if os.path.isdir(os.path.join(modules_folder, name)) and name != "__pycache__")


def ordered_folder_names(enabled: bool) -> List[str]:
    """List, in the load order, the folder names of the modules that the profile enables or disables."""
    profile = stock_profile()
    configuration: Dict[str, dict] = profile.get("configuration", {})
    return [os.path.basename(profile["modules"][name]) for name in profile["load_order"] if configuration.get(name, {}).get("enabled", True) is enabled]


# CORE - STOCK PROFILE TESTS ---------------------------------------------------------------- #


class StockProfileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        home = tempfile.TemporaryDirectory()
        cls.addClassCleanup(home.cleanup)
        cls.home_folder = home.name
        cls.issues = Issues()
        cls.resolved = resolve_profile(STOCK_PROFILE_FOLDER, None, STOCK_PROFILE_FOLDER, home.name, str(ENGINE_ROOT), read_engine_version(ENGINE_ROOT), cls.issues, environ={})
        cls.stock = [module for module in cls.resolved.modules if not module.entry.is_baseline]
        cls.loaded = {os.path.basename(module.folder): module for module in cls.stock}

    def test_the_real_files_resolve_with_no_issue_and_skip_only_the_modules_marked_off(self) -> None:
        self.assertEqual([], self.issues.as_dicts())
        self.assertEqual([(name, REASON_OFF) for name in ordered_folder_names(False)], [(os.path.basename(entry.path), entry.reason) for entry in self.resolved.skipped])

    def test_it_names_the_baseline_and_every_stock_module_by_its_path_in_the_engine_form(self) -> None:
        expected = [f"{ENGINE_PATH_PREFIX}{BASELINE_FOLDER_NAME}", *(f"{ENGINE_PATH_PREFIX}{MODULES_FOLDER_NAME}/{name}" for name in module_folders())]
        self.assertEqual(sorted(expected), sorted(stock_profile()["modules"].values()))

    def test_each_name_is_the_prefix_and_the_folders_name_and_is_the_label_of_the_module(self) -> None:
        paths = stock_profile()["modules"]
        folders = [os.path.basename(path.removeprefix(ENGINE_PATH_PREFIX)) for path in paths.values()]
        self.assertEqual([f"{STOCK_NAME_PREFIX}{folder}" for folder in folders], list(paths))
        self.assertEqual(sorted(paths), sorted(module.label for module in self.resolved.modules))

    def test_it_is_named_by_its_folder_is_launched_for_no_brand_and_extends_nothing(self) -> None:
        profile = self.resolved.profile
        self.assertEqual(STOCK_PROFILE_FOLDER_NAME, profile.name)
        self.assertTrue(profile.description)
        self.assertEqual([], brands_of_profile(STOCK_PROFILE_FOLDER, self.home_folder, ENGINE_ROOT))
        self.assertIsNone(profile.extends)
        self.assertEqual([STOCK_PROFILE_FOLDER], [link.folder for link in self.resolved.chain])

    def test_it_loads_the_baseline_then_every_stock_module_in_its_order_from_the_engine_modules_folder(self) -> None:
        self.assertTrue(self.resolved.modules[0].entry.is_baseline)
        self.assertEqual(ordered_folder_names(True), [os.path.basename(module.folder) for module in self.stock])
        for module in self.stock:
            self.assertEqual(os.path.join(ENGINE_ROOT, MODULES_FOLDER_NAME, os.path.basename(module.folder)), os.path.normpath(module.folder))

    def test_every_folder_of_the_modules_folder_is_listed_once_in_the_load_order(self) -> None:
        profile = stock_profile()
        self.assertEqual(module_folders(), sorted(os.path.basename(profile["modules"][name]) for name in profile["load_order"]))

    def test_the_load_order_is_alphabetical(self) -> None:
        listed = stock_profile()["load_order"]
        self.assertEqual(sorted(listed), listed)

    def test_the_exempt_skills_are_skills_that_the_loaded_modules_bring(self) -> None:
        skills = gather_content(self.resolved.modules, [], Issues())["skills"].entries
        exempt = self.loaded[CONTENT_MODULE].settings["budgets"]["exempt_skills"]
        self.assertEqual([], [name for name in exempt if name not in skills])

    def test_each_tier_carries_content_types_that_the_loaded_modules_declare(self) -> None:
        declared = {content_type["name"] for module in self.resolved.modules for content_type in module.declaration.content_types}
        carried = self.loaded[WORKERS_MODULE].settings["tiers"]["tier_content_types"]
        self.assertEqual(list(WORKER_TIERS), list(carried))
        for tier, content_types in carried.items():
            self.assertTrue(content_types, tier)
            self.assertEqual([], [name for name in content_types if name not in declared], tier)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
