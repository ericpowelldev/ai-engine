"""Tests of resolving a profile: the load order, the loaded modules, the settings, the envs, and their warnings."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import write_json
from baseline.issues.issues import Issues
from baseline.modules.engine_version import parse_version
from baseline.profiles.resolve import (
    REASON_NO_MODULE,
    REASON_NO_PATH,
    REASON_OFF,
    REASON_SAME_PATH,
    REASON_UNREADABLE,
    ResolvedProfile,
    resolve_profile,
)

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_VERSION = parse_version("3.1.0")

# CORE - RESOLVE TESTS ---------------------------------------------------------------- #


class ResolveProfileTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = os.path.abspath(self._temp.name)
        self.home = os.path.join(self.root, "home")
        os.makedirs(self.home)
        self.issues = Issues()
        self.stock = self.profile("engine/profiles/stock", {"name": "stock"})
        self.launched = self.profile("profiles/bakery", {"brands": ["brandx"]})

    def module(self, relative: str, options: Optional[dict] = None, name: str = "") -> str:
        """Make a module folder with a module.json and give its path."""
        folder = os.path.join(self.root, relative)
        write_json(os.path.join(folder, "module.json"), {"name": name or os.path.basename(folder), "options": options or {}})
        return folder

    def profile(self, relative: str, data: dict) -> str:
        """Make a profile folder with a profile.json and give its path."""
        folder = os.path.join(self.root, relative)
        write_json(os.path.join(folder, "profile.json"), data)
        return folder

    def order(self, folder: str, entries: List[dict], local: bool = False, inherit: Optional[bool] = None) -> None:
        """Write a profile's shared or local load order."""
        data: dict = {"modules": entries}
        if inherit is not None:
            data["inherit"] = inherit
        write_json(os.path.join(folder, ".local" if local else "", "load-order.json"), data)

    def config(self, folder: str, data: dict, local: bool = False) -> str:
        """Write a profile's shared or local module config and give its path."""
        path = os.path.join(folder, ".local" if local else "", "module-config.json")
        write_json(path, data)
        return path

    def resolve(self, project: Optional[str] = None) -> ResolvedProfile:
        return resolve_profile(self.launched, project, self.stock, self.home, ENGINE_VERSION, self.issues)

    def issues_from(self, source: str) -> List[str]:
        """List the messages of the issues that a source raised."""
        return [item.message for item in self.issues if item.source == source]

    def stock_modules(self) -> None:
        """Give the engine's own profile the modules alpha, beta (off), and gamma."""
        self.module("engine/modules/alpha", {"size": 1, "tags": ["a"]})
        self.module("engine/modules/beta")
        self.module("engine/modules/gamma")
        self.order(self.stock, [
            {"name": "alpha", "path": "../../modules/alpha"},
            {"name": "beta", "path": "../../modules/beta", "enabled": False},
            {"name": "gamma", "path": "../../modules/gamma"},
        ])

    # The load order //

    def test_the_load_order_goes_through_the_chain_shared_file_then_local_file(self) -> None:
        self.stock_modules()
        self.module("modules/recipes")
        self.module("elsewhere/till")
        base = self.profile("profiles/base", {})
        self.order(base, [{"name": "recipes", "path": "../../modules/recipes", "after": "alpha"}])
        self.order(base, [{"name": "recipes", "before": "alpha"}], local=True)
        write_json(os.path.join(self.launched, "profile.json"), {"extends": "../base"})
        self.order(self.launched, [{"name": "till", "path": "../../elsewhere/till"}, {"name": "gamma", "remove": True}])
        resolved = self.resolve()
        self.assertEqual([profile.name for profile in resolved.chain], ["stock", "base", "bakery"])
        self.assertEqual(resolved.profile.folder, self.launched)
        self.assertEqual([entry.name for entry in resolved.entries], ["recipes", "alpha", "beta", "till"])
        self.assertEqual([module.name for module in resolved.modules], ["recipes", "alpha", "till"])
        self.assertEqual(resolved.modules[2].folder, os.path.join(self.root, "elsewhere", "till"))
        self.assertEqual(resolved.modules[2].declaration.name, "till")
        self.assertEqual([(entry.name, entry.reason) for entry in resolved.skipped], [("beta", REASON_OFF)])
        self.assertEqual(resolved.skipped[0].file, os.path.join(self.stock, "load-order.json"))
        self.assertEqual(len(self.issues), 0)

    def test_a_project_profile_is_laid_over_last_and_its_extends_is_ignored(self) -> None:
        self.stock_modules()
        self.module("modules/other")
        self.module("cakes/.module", name="cakes")
        other = self.profile("profiles/other", {})
        self.order(other, [{"name": "other", "path": "../../modules/other"}])
        project = self.profile("cakes/.profile", {"extends": "../../profiles/other"})
        self.order(project, [{"name": "cakes", "path": "../.module"}])
        self.order(project, [{"name": "alpha", "enabled": False}], local=True)
        self.order(self.launched, [{"name": "beta", "enabled": True}])
        resolved = self.resolve(project)
        self.assertEqual(resolved.project_profile.name, "cakes")
        self.assertEqual(resolved.profile.folder, self.launched)
        self.assertEqual([module.name for module in resolved.modules], ["beta", "gamma", "cakes"])
        self.assertEqual(len(self.issues), 0)

    def test_entries_that_do_not_load_are_skipped_with_their_reason(self) -> None:
        self.stock_modules()
        os.makedirs(os.path.join(self.root, "modules", "empty"))
        broken = os.path.join(self.root, "modules", "broken")
        write_json(os.path.join(broken, "module.json"), ["not", "an", "object"])
        order_file = os.path.join(self.launched, "load-order.json")
        self.order(self.launched, [
            {"name": "ghost"},
            {"name": "empty", "path": "../../modules/empty"},
            {"name": "broken", "path": "../../modules/broken"},
        ])
        resolved = self.resolve()
        reasons = {entry.name: (entry.reason, entry.file) for entry in resolved.skipped}
        self.assertEqual(reasons["ghost"], (REASON_NO_PATH, order_file))
        self.assertEqual(reasons["empty"], (REASON_NO_MODULE, order_file))
        self.assertEqual(reasons["broken"], (REASON_UNREADABLE, os.path.join(broken, "module.json")))
        self.assertEqual([module.name for module in resolved.modules], ["alpha", "gamma"])
        self.assertTrue(any("empty" in message for message in self.issues_from(order_file)))
        self.assertTrue(any("ghost" in message for message in self.issues_from(order_file)))

    def test_an_entry_whose_path_another_entry_loads_is_skipped_with_its_reason(self) -> None:
        self.stock_modules()
        order_file = os.path.join(self.launched, "load-order.json")
        self.order(self.launched, [{"name": "twin", "path": "../../engine/modules/alpha"}])
        resolved = self.resolve()
        self.assertEqual([module.name for module in resolved.modules], ["alpha", "gamma"])
        self.assertEqual([(entry.name, entry.reason, entry.file) for entry in resolved.skipped if entry.name == "twin"], [("twin", REASON_SAME_PATH, order_file)])

    def test_a_list_that_does_not_inherit_names_the_engine_entries_it_lacks_in_one_line(self) -> None:
        self.stock_modules()
        order_file = os.path.join(self.launched, "load-order.json")
        self.order(self.launched, [{"name": "alpha", "path": "../../engine/modules/alpha"}, {"name": "gamma", "remove": True}], inherit=False)
        resolved = self.resolve()
        self.assertEqual([entry.name for entry in resolved.entries], ["alpha"])
        lines = self.issues_from(order_file)
        self.assertEqual(len(lines), 1)
        self.assertIn("beta, gamma", lines[0])
        self.assertNotIn("alpha", lines[0])

    def test_a_list_that_does_not_inherit_and_states_every_engine_entry_is_silent(self) -> None:
        self.stock_modules()
        self.order(self.launched, [
            {"name": "gamma", "path": "../../engine/modules/gamma"},
            {"name": "alpha", "path": "../../engine/modules/alpha"},
            {"name": "beta", "path": "../../engine/modules/beta", "enabled": False},
        ], inherit=False)
        resolved = self.resolve()
        self.assertEqual([module.name for module in resolved.modules], ["gamma", "alpha"])
        self.assertEqual(len(self.issues), 0)

    # The settings //

    def test_settings_merge_from_the_defaults_through_every_file_in_order(self) -> None:
        self.stock_modules()
        base = self.profile("profiles/base", {})
        project = self.profile("cakes/.profile", {})
        write_json(os.path.join(self.launched, "profile.json"), {"extends": "../base"})
        self.config(self.stock, {"modules": {"alpha": {"size": 2, "tags": []}}})
        self.config(self.stock, {"modules": {"alpha": {"size": 3}}}, local=True)
        base_local = self.config(base, {"modules": {"alpha": {"size": 5, "tags": ["local"]}}}, local=True)
        self.config(self.launched, {"modules": {"alpha": {"size": 4}}})
        self.config(project, {"modules": {"alpha": {"size": 6}}})
        project_local = self.config(project, {"modules": {"alpha": {"size": 7, "tags": ""}}}, local=True)
        alpha = self.resolve(project).modules[0]
        self.assertEqual(alpha.settings, {"size": 7, "tags": ["local"]})
        self.assertEqual(alpha.setting_sources, {"size": project_local, "tags": base_local})
        self.assertEqual(len(self.issues), 0)

    def test_a_local_file_never_wins_over_a_profile_that_extends_it(self) -> None:
        self.stock_modules()
        base = self.profile("profiles/base", {})
        write_json(os.path.join(self.launched, "profile.json"), {"extends": "../base"})
        self.config(base, {"modules": {"alpha": {"size": 9}}}, local=True)
        launched_shared = self.config(self.launched, {"modules": {"alpha": {"size": 4}}})
        alpha = self.resolve().modules[0]
        self.assertEqual((alpha.settings["size"], alpha.setting_sources["size"]), (4, launched_shared))

    def test_a_module_with_no_settings_keeps_its_defaults_with_its_module_file_as_source(self) -> None:
        self.stock_modules()
        alpha = self.resolve().modules[0]
        self.assertEqual(alpha.settings, {"size": 1, "tags": ["a"]})
        self.assertEqual(set(alpha.setting_sources.values()), {os.path.join(alpha.folder, "module.json")})

    def test_a_setting_the_module_lacks_is_reported_by_name(self) -> None:
        self.stock_modules()
        shared = self.config(self.launched, {"modules": {"alpha": {"sise": 2}}})
        alpha = self.resolve().modules[0]
        lines = self.issues_from(shared)
        self.assertEqual(len(lines), 1)
        self.assertIn("sise", lines[0])
        self.assertEqual(alpha.settings["size"], 1)

    def test_settings_for_an_entry_that_does_not_load_are_reported_except_from_the_engines_profile(self) -> None:
        self.stock_modules()
        self.config(self.stock, {"modules": {"beta": {"level": 1}}})
        shared = self.config(self.launched, {"modules": {"beta": {}, "nowhere": {"level": 2}}})
        self.resolve()
        lines = self.issues_from(shared)
        self.assertEqual(len(lines), 2)
        self.assertTrue(any("beta" in line for line in lines))
        self.assertTrue(any("nowhere" in line for line in lines))
        self.assertEqual(len(self.issues), 2)

    # The envs //

    def test_envs_merge_through_the_chain_and_secrets_come_from_shared_and_local_files(self) -> None:
        self.config(self.stock, {"envs": {"REGION": "north", "MODE": "plain"}})
        shared = self.config(self.launched, {"envs": {"REGION": "south", "MODE": ""}, "secret_envs": ["TOKEN"]})
        local = self.config(self.launched, {"envs": {"KEY": "abc", "TOKEN": "xyz"}, "secret_envs": ["KEY"]}, local=True)
        envs = self.resolve().envs
        self.assertEqual(envs.values, {"REGION": "south", "MODE": "plain", "KEY": "abc", "TOKEN": "xyz"})
        self.assertEqual(envs.sources["REGION"], shared)
        self.assertEqual(envs.sources["KEY"], local)
        self.assertEqual(envs.secrets, frozenset({"KEY", "TOKEN"}))
        self.assertEqual(len(self.issues), 0)

    def test_a_secret_env_whose_value_a_shared_file_states_is_reported(self) -> None:
        shared = self.config(self.launched, {"envs": {"KEY": "abc"}})
        self.config(self.launched, {"secret_envs": ["KEY"]}, local=True)
        envs = self.resolve().envs
        self.assertIn("KEY", envs.secrets)
        lines = self.issues_from(shared)
        self.assertEqual(len(lines), 1)
        self.assertIn("KEY", lines[0])

    def test_an_unusable_secret_list_makes_every_env_a_secret(self) -> None:
        self.config(self.stock, {"envs": {"A": "1"}})
        local = self.config(self.launched, {"envs": {"B": "2"}, "secret_envs": "B"}, local=True)
        envs = self.resolve().envs
        self.assertEqual(envs.secrets, frozenset({"A", "B"}))
        self.assertEqual(len(self.issues_from(local)), 1)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
