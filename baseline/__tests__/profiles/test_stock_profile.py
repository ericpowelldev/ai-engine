"""Tests of the engine's own profile as it is on disk: it resolves with no issue, names no brand, extends nothing, loads every stock module from the engine's modules folder in its order with the module that maintains the engine off, and its settings name only items that the loaded modules bring."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest

from baseline.contributions.procedures import gather_procedures
from baseline.file_names import ENGINE_ROOT, LOAD_ORDER_FILE_NAME, MODULE_CONFIG_FILE_NAME, MODULES_FOLDER_NAME, STOCK_PROFILE_FOLDER, STOCK_PROFILE_FOLDER_NAME
from baseline.issues.issues import Issues
from baseline.modules.engine_version import read_engine_version
from baseline.profiles.profile_file import ENGINE_PATH_PREFIX
from baseline.profiles.resolve import REASON_OFF, resolve_profile
from lib.forms.worker_tiers import WORKER_TIERS

# CONSTANTS ---------------------------------------------------------------- #

LOADED_MODULES = [
    "content-placeholders",
    "content-type-activities",
    "content-type-checks",
    "content-type-flows",
    "content-type-glossary",
    "content-type-guides",
    "content-type-instructions",
    "content-type-settings",
    "content-type-amendments",
    "content-budgets",
    "content-entry",
    "content-lookup",
    "content-on-demand",
    "content-outside-changes",
    "content-retro",
    "content-scoring",
    "worker-limits",
    "worker-tiers",
    "session-values",
    "session-hang-check",
    "session-orientation",
    "session-stack",
    "session-status-line",
    "session-usage",
    "session-wrap",
    "project-atlas",
    "profile-creation",
    "profile-doctor",
    "module-creation",
    "engine-study",
    "engine-update",
    "maintenance-module",
    "agent-claude",
]
OFF_MODULES = ["maintenance-engine"]
BUDGETS_MODULE = "content-budgets"
GLOSSARY_MODULE = "content-type-glossary"
TIERS_MODULE = "worker-tiers"

# CORE - STOCK PROFILE TESTS ---------------------------------------------------------------- #


class StockProfileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        home = tempfile.TemporaryDirectory()
        cls.addClassCleanup(home.cleanup)
        cls.issues = Issues()
        cls.resolved = resolve_profile(STOCK_PROFILE_FOLDER, None, STOCK_PROFILE_FOLDER, home.name, str(ENGINE_ROOT), read_engine_version(ENGINE_ROOT), cls.issues)
        cls.loaded = {os.path.basename(module.folder): module for module in cls.resolved.modules}

    def test_the_real_files_resolve_with_no_issue_and_skip_only_the_modules_marked_off(self) -> None:
        self.assertEqual([], self.issues.as_dicts())
        self.assertEqual([(name, REASON_OFF) for name in OFF_MODULES], [(os.path.basename(entry.path), entry.reason) for entry in self.resolved.skipped])

    def test_every_entry_states_its_path_in_the_engine_form(self) -> None:
        with open(os.path.join(STOCK_PROFILE_FOLDER, LOAD_ORDER_FILE_NAME), encoding="utf-8") as file:
            entries = json.load(file)["modules"]
        self.assertTrue(entries)
        for entry in entries:
            self.assertTrue(entry["path"].startswith(ENGINE_PATH_PREFIX + MODULES_FOLDER_NAME + "/"), entry["path"])
            self.assertNotIn("name", entry)

    def test_the_module_config_holds_no_settings_of_a_module(self) -> None:
        with open(os.path.join(STOCK_PROFILE_FOLDER, MODULE_CONFIG_FILE_NAME), encoding="utf-8") as file:
            config = json.load(file)
        self.assertNotIn("modules", config)

    def test_it_is_named_by_its_folder_names_no_brand_and_extends_nothing(self) -> None:
        profile = self.resolved.profile
        self.assertEqual(STOCK_PROFILE_FOLDER_NAME, profile.name)
        self.assertTrue(profile.description)
        self.assertEqual([], profile.brands)
        self.assertIsNone(profile.extends)
        self.assertEqual([STOCK_PROFILE_FOLDER], [link.folder for link in self.resolved.chain])

    def test_it_loads_every_stock_module_in_its_order_from_the_engine_modules_folder(self) -> None:
        self.assertEqual(LOADED_MODULES, list(self.loaded))
        for module in self.resolved.modules:
            self.assertEqual(os.path.join(ENGINE_ROOT, MODULES_FOLDER_NAME, os.path.basename(module.folder)), os.path.normpath(module.folder))

    def test_every_folder_of_the_modules_folder_is_listed_once(self) -> None:
        modules_folder = os.path.join(ENGINE_ROOT, MODULES_FOLDER_NAME)
        folders = sorted(name for name in os.listdir(modules_folder) if os.path.isdir(os.path.join(modules_folder, name)))
        self.assertEqual(folders, sorted(LOADED_MODULES + OFF_MODULES))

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
        carried = self.loaded[TIERS_MODULE].settings["tier_content_types"]
        self.assertEqual(list(WORKER_TIERS), list(carried))
        for tier, content_types in carried.items():
            self.assertTrue(content_types, tier)
            self.assertEqual([], [name for name in content_types if name not in declared], tier)


if __name__ == "__main__":
    unittest.main()
