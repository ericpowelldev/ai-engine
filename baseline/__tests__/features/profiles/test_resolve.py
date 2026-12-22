"""Tests of resolving a profile: the load order, the loaded modules, the settings, the envs, and their warnings."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import write_json
from baseline.features.issues.issues import Issues
from baseline.features.modules.engine_version import parse_version
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX
from baseline.features.profiles.resolve import (
    REAL_ENVIRONMENT_SOURCE,
    REASON_NO_MODULE,
    REASON_OFF,
    REASON_UNREADABLE,
    ProfileFolderError,
    ResolvedProfile,
    resolve_profile,
    resolve_profile_envs,
)

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_VERSION = parse_version("3.1.0")

# CORE - RESOLVE TESTS ---------------------------------------------------------------- #


class ResolveProfileTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = os.path.abspath(self._temp.name)
        self.engine = os.path.join(self.root, "engine")
        self.home = os.path.join(self.root, "home")
        os.makedirs(self.home)
        self.issues = Issues()
        self.baseline = self.module("engine/baseline", {"tone": "plain"})
        self.stock = self.profile("engine/profiles/stock", {"name": "stock"})
        self.launched = self.profile("profiles/bakery", {})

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

    def order(self, folder: str, entries: List[dict], local: bool = False, inherit: Optional[bool] = None) -> str:
        """Write a profile's shared or local load order and give its path."""
        data: dict = {"modules": entries}
        if inherit is not None:
            data["inherit"] = inherit
        path = os.path.join(folder, ".local" if local else "", "load-order.json")
        write_json(path, data)
        return path

    def config(self, folder: str, data: dict, local: bool = False) -> str:
        """Write a profile's shared or local envs file and give its path."""
        path = os.path.join(folder, ".local" if local else "", "envs.json")
        write_json(path, data)
        return path

    def resolve(self, project: Optional[str] = None) -> ResolvedProfile:
        """Resolve the launched profile, check that the baseline comes first, and take it out, so that a test sees the modules it lists."""
        resolved = resolve_profile(self.launched, project, self.stock, self.home, self.engine, ENGINE_VERSION, self.issues, environ={})
        self.assertEqual((resolved.entries.pop(0).path, resolved.modules[0].folder), (self.baseline, self.baseline))
        self.baseline_module = resolved.modules.pop(0)
        return resolved

    def issues_from(self, source: str) -> List[str]:
        """List the messages of the issues that a source raised."""
        return [item.message for item in self.issues if item.source == source]

    def stock_modules(self) -> None:
        """Give the engine's own profile the modules alpha, beta (off), and gamma."""
        self.module("engine/modules/alpha", {"size": 1, "tags": ["a"]})
        self.module("engine/modules/beta")
        self.module("engine/modules/gamma")
        self.order(self.stock, [
            {"path": "../../modules/alpha"},
            {"path": "../../modules/beta", "enabled": False},
            {"path": "../../modules/gamma"},
        ])

    # The load order //

    def test_the_load_order_goes_through_the_chain_shared_file_then_local_file(self) -> None:
        self.stock_modules()
        self.module("modules/recipes")
        self.module("elsewhere/till")
        base = self.profile("profiles/base", {})
        self.order(base, [{"path": "../../modules/recipes", "after": "../../engine/modules/alpha"}])
        self.order(base, [{"path": "../../../modules/recipes", "before": "../../../engine/modules/alpha"}], local=True)
        write_json(os.path.join(self.launched, "profile.json"), {"extends": "../base"})
        self.order(self.launched, [{"path": "../../elsewhere/till"}, {"path": "../../engine/modules/gamma", "remove": True}])
        resolved = self.resolve()
        self.assertEqual([profile.name for profile in resolved.chain], ["stock", "base", "bakery"])
        self.assertEqual(resolved.profile.folder, self.launched)
        self.assertEqual([os.path.basename(entry.path) for entry in resolved.entries], ["recipes", "alpha", "beta", "till"])
        self.assertEqual([os.path.basename(module.folder) for module in resolved.modules], ["recipes", "alpha", "till"])
        self.assertEqual(resolved.modules[2].folder, os.path.join(self.root, "elsewhere", "till"))
        self.assertEqual(resolved.modules[2].label, "till")
        self.assertEqual([(os.path.basename(entry.path), entry.reason) for entry in resolved.skipped], [("beta", REASON_OFF)])
        self.assertEqual(resolved.skipped[0].file, os.path.join(self.stock, "load-order.json"))
        self.assertEqual(len(self.issues), 0)

    def test_a_project_profile_is_laid_over_last_and_its_extends_is_ignored(self) -> None:
        self.stock_modules()
        self.module("modules/other")
        self.module("cakes/.module", name="cakes")
        other = self.profile("profiles/other", {})
        self.order(other, [{"path": "../../modules/other"}])
        project = self.profile("cakes/.profile", {"extends": "../../profiles/other"})
        self.order(project, [{"path": "../.module"}])
        self.order(project, [{"path": "../../../engine/modules/alpha", "enabled": False}], local=True)
        self.order(self.launched, [{"path": "../../engine/modules/beta", "enabled": True}])
        resolved = self.resolve(project)
        self.assertEqual(resolved.project_profile.name, "cakes")
        self.assertEqual(resolved.profile.folder, self.launched)
        self.assertEqual([os.path.basename(module.folder) for module in resolved.modules], ["beta", "gamma", ".module"])
        self.assertEqual(resolved.modules[-1].label, "cakes")
        self.assertEqual(len(self.issues), 0)

    def test_entries_that_do_not_load_are_skipped_with_their_reason(self) -> None:
        self.stock_modules()
        os.makedirs(os.path.join(self.root, "modules", "empty"))
        broken = os.path.join(self.root, "modules", "broken")
        write_json(os.path.join(broken, "module.json"), ["not", "an", "object"])
        order_file = os.path.join(self.launched, "load-order.json")
        self.order(self.launched, [
            {"enabled": True},
            {"path": "../../modules/empty"},
            {"path": "../../modules/broken"},
        ])
        resolved = self.resolve()
        reasons = {os.path.basename(entry.path): (entry.reason, entry.file) for entry in resolved.skipped}
        self.assertEqual(reasons["empty"], (REASON_NO_MODULE, order_file))
        self.assertEqual(reasons["broken"], (REASON_UNREADABLE, os.path.join(broken, "module.json")))
        self.assertEqual(reasons["beta"], (REASON_OFF, os.path.join(self.stock, "load-order.json")))
        self.assertEqual([os.path.basename(module.folder) for module in resolved.modules], ["alpha", "gamma"])
        self.assertEqual(len(self.issues_from(order_file)), 2)

    def test_an_engine_path_reaches_the_module_that_a_relative_path_lists(self) -> None:
        self.stock_modules()
        self.order(self.launched, [{"path": ENGINE_PATH_PREFIX + "modules/alpha", "options": {"size": 9}}])
        resolved = self.resolve()
        self.assertEqual([os.path.basename(module.folder) for module in resolved.modules], ["alpha", "gamma"])
        self.assertEqual(resolved.modules[0].settings["size"], 9)
        self.assertEqual(len(self.issues), 0)

    def test_a_list_that_does_not_inherit_names_the_engine_entries_it_lacks_in_one_line(self) -> None:
        self.stock_modules()
        order_file = os.path.join(self.launched, "load-order.json")
        self.order(self.launched, [{"path": "../../engine/modules/alpha"}, {"path": "../../engine/modules/gamma", "remove": True}], inherit=False)
        resolved = self.resolve()
        self.assertEqual([os.path.basename(entry.path) for entry in resolved.entries], ["alpha"])
        lines = self.issues_from(order_file)
        self.assertEqual(len(lines), 1)
        self.assertIn(os.path.join(self.root, "engine", "modules", "beta"), lines[0])
        self.assertIn(os.path.join(self.root, "engine", "modules", "gamma"), lines[0])
        self.assertNotIn(os.path.join(self.root, "engine", "modules", "alpha"), lines[0])

    def test_a_list_that_does_not_inherit_and_states_every_engine_entry_is_silent(self) -> None:
        self.stock_modules()
        self.order(self.launched, [
            {"path": "../../engine/modules/gamma"},
            {"path": "../../engine/modules/alpha"},
            {"path": "../../engine/modules/beta", "enabled": False},
        ], inherit=False)
        resolved = self.resolve()
        self.assertEqual([os.path.basename(module.folder) for module in resolved.modules], ["gamma", "alpha"])
        self.assertEqual(len(self.issues), 0)

    # The baseline //

    def test_a_load_order_sets_the_options_of_the_baseline_and_can_do_nothing_else_to_it(self) -> None:
        self.stock_modules()
        baseline = ENGINE_PATH_PREFIX + "baseline"
        cases = (
            ({"options": {"tone": "warm"}}, "warm", 0),
            ({"enabled": True}, "plain", 0),
            ({"enabled": False, "options": {"tone": "warm"}}, "warm", 1),
            ({"remove": True}, "plain", 1),
            ({"after": "../../engine/modules/alpha"}, "plain", 1),
        )
        for fields, tone, count in cases:
            for inherit in (True, False):
                with self.subTest(fields=fields, inherit=inherit):
                    self.order(self.launched, [{"path": baseline, **fields}], inherit=inherit)
                    self.issues = Issues()
                    self.resolve()
                    self.assertEqual(self.baseline_module.settings["tone"], tone)
                    self.assertEqual(len([issue for issue in self.issues if "the baseline cannot" in issue.message]), count)

    def test_a_projects_profile_cannot_turn_the_baseline_off_and_a_list_that_does_not_inherit_drops_its_earlier_options(self) -> None:
        baseline = ENGINE_PATH_PREFIX + "baseline"
        self.order(self.launched, [{"path": baseline, "options": {"tone": "warm"}}])
        project = self.profile("cakes/.profile", {})
        self.order(project, [{"path": baseline, "enabled": False}], inherit=False)
        self.resolve(project)
        self.assertEqual(self.baseline_module.settings["tone"], "plain")
        self.assertEqual(len(self.issues), 1)

    def test_an_entry_placed_before_the_baseline_goes_right_after_it_with_an_issue(self) -> None:
        self.stock_modules()
        self.module("modules/early")
        self.order(self.launched, [{"path": "../../modules/early", "before": ENGINE_PATH_PREFIX + "baseline"}])
        self.assertEqual([os.path.basename(entry.path) for entry in self.resolve().entries], ["early", "alpha", "beta", "gamma"])
        self.assertEqual(len(self.issues), 1)

    def test_a_profile_that_switches_a_feature_of_the_baseline_changes_nothing_with_an_issue(self) -> None:
        write_json(os.path.join(self.baseline, "module.json"), {"options": {"tone": "plain"}, "features": {"till": True}})
        self.order(self.launched, [{"path": ENGINE_PATH_PREFIX + "baseline", "options": {"tone": "warm", "features": {"till": False}}}])
        self.resolve()
        self.assertEqual((self.baseline_module.features, self.baseline_module.settings["tone"]), ({"till": True}, "warm"))
        self.assertEqual(["fixed" in issue.message for issue in self.issues], [True])

    # The features //

    def test_a_profile_switches_the_features_that_the_module_lists_and_each_other_switch_is_an_issue(self) -> None:
        till = os.path.join(self.root, "modules", "till")
        write_json(os.path.join(till, "module.json"), {"features": {"count": True, "alarm": False, "bell": True}})
        base = self.profile("profiles/base", {})
        write_json(os.path.join(self.launched, "profile.json"), {"extends": "../base"})
        self.order(base, [{"path": till, "options": {"features": {"alarm": True, "bell": False}}}])
        order_file = self.order(self.launched, [{"path": till, "options": {"features": {"bell": True, "count": "no", "drawer": True}}}])
        module = self.resolve().modules[0]
        self.assertEqual(list(module.features.items()), [("count", True), ("alarm", True), ("bell", True)])
        self.assertEqual(module.setting_sources["features.bell"], order_file)
        self.assertEqual(len(self.issues_from(order_file)), 2)
        self.order(self.launched, [{"path": till, "options": {"features": False}}])
        self.assertEqual(self.resolve().modules[0].features["alarm"], True)
        self.assertEqual(len(self.issues_from(order_file)), 3)

    def test_a_features_folder_that_the_module_does_not_list_is_an_issue(self) -> None:
        module = self.module("modules/till")
        for name in ("count", "__pycache__", ".hidden"):
            os.makedirs(os.path.join(module, "features", name))
        self.order(self.launched, [{"path": module}])
        self.resolve()
        self.assertEqual(["features/count/" in issue.message for issue in self.issues], [True])

    # The settings //

    def test_options_merge_from_the_defaults_through_every_file_in_order(self) -> None:
        self.module("engine/modules/alpha", {"size": 1, "tags": ["a"]})
        self.module("engine/modules/beta")
        self.module("engine/modules/gamma")
        base = self.profile("profiles/base", {})
        project = self.profile("cakes/.profile", {})
        write_json(os.path.join(self.launched, "profile.json"), {"extends": "../base"})
        alpha_path = ENGINE_PATH_PREFIX + "modules/alpha"
        self.order(self.stock, [
            {"path": alpha_path, "options": {"size": 2, "tags": []}},
            {"path": "../../modules/beta", "enabled": False},
            {"path": "../../modules/gamma"},
        ])
        self.order(self.stock, [{"path": alpha_path, "options": {"size": 3}}], local=True)
        base_local = self.order(base, [{"path": alpha_path, "options": {"size": 5, "tags": ["local"]}}], local=True)
        self.order(self.launched, [{"path": alpha_path, "options": {"size": 4}}])
        self.order(project, [{"path": alpha_path, "options": {"size": 6}}])
        project_local = self.order(project, [{"path": alpha_path, "options": {"size": 7, "tags": ""}}], local=True)
        alpha = self.resolve(project).modules[0]
        self.assertEqual(alpha.settings, {"size": 7, "tags": ["local"]})
        self.assertEqual(alpha.setting_sources, {"size": project_local, "tags": base_local})
        self.assertEqual(len(self.issues), 0)

    def test_a_local_file_never_wins_over_a_profile_that_extends_it(self) -> None:
        self.stock_modules()
        base = self.profile("profiles/base", {})
        write_json(os.path.join(self.launched, "profile.json"), {"extends": "../base"})
        self.order(base, [{"path": ENGINE_PATH_PREFIX + "modules/alpha", "options": {"size": 9}}], local=True)
        launched_shared = self.order(self.launched, [{"path": ENGINE_PATH_PREFIX + "modules/alpha", "options": {"size": 4}}])
        alpha = self.resolve().modules[0]
        self.assertEqual((alpha.settings["size"], alpha.setting_sources["size"]), (4, launched_shared))

    def test_a_module_with_no_options_keeps_its_defaults_with_its_module_file_as_source(self) -> None:
        self.stock_modules()
        alpha = self.resolve().modules[0]
        self.assertEqual(alpha.settings, {"size": 1, "tags": ["a"]})
        self.assertEqual(set(alpha.setting_sources.values()), {os.path.join(alpha.folder, "module.json")})

    def test_an_option_the_module_lacks_is_reported(self) -> None:
        self.stock_modules()
        order_file = self.order(self.launched, [{"path": "../../engine/modules/alpha", "options": {"sise": 2}}])
        alpha = self.resolve().modules[0]
        lines = self.issues_from(order_file)
        self.assertEqual(len(lines), 1)
        self.assertIn("sise", lines[0])
        self.assertEqual(alpha.settings["size"], 1)

    def test_options_that_are_not_an_object_are_reported_and_ignored(self) -> None:
        self.stock_modules()
        order_file = self.order(self.launched, [{"path": "../../engine/modules/alpha", "options": [1]}])
        alpha = self.resolve().modules[0]
        self.assertEqual(len(self.issues_from(order_file)), 1)
        self.assertEqual(alpha.settings, {"size": 1, "tags": ["a"]})

    def test_an_envs_file_with_settings_sets_nothing(self) -> None:
        self.stock_modules()
        self.config(self.launched, {"modules": {"alpha": {"size": 8}}})
        alpha = self.resolve().modules[0]
        self.assertEqual(alpha.settings["size"], 1)
        self.assertEqual(len(self.issues), 0)

    def test_a_secret_option_in_the_local_load_order_applies(self) -> None:
        self.stock_modules()
        local_file = self.order(self.launched, [{"path": "../../../engine/modules/alpha", "options": {"size": 11}}], local=True)
        alpha = self.resolve().modules[0]
        self.assertEqual((alpha.settings["size"], alpha.setting_sources["size"]), (11, local_file))

    def test_two_modules_with_one_label_both_load(self) -> None:
        self.module("modules/one/till", name="till")
        self.module("modules/two/till", name="till")
        self.order(self.launched, [{"path": "../../modules/one/till"}, {"path": "../../modules/two/till"}])
        resolved = self.resolve()
        self.assertEqual([module.label for module in resolved.modules], ["till", "till"])
        self.assertNotEqual(resolved.modules[0].folder, resolved.modules[1].folder)
        self.assertEqual(len(self.issues), 0)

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

    def real_environment_files(self) -> None:
        """Write a profile whose SITE env has no value and whose TOKEN secret is stated nowhere."""
        self.config(self.launched, {"envs": {"SITE": ""}, "secret_envs": ["TOKEN"]})

    def test_an_env_with_no_value_in_any_file_takes_the_real_variable(self) -> None:
        self.real_environment_files()
        resolved = resolve_profile(self.launched, None, self.stock, self.home, self.engine, ENGINE_VERSION, self.issues, environ={"SITE": "a", "TOKEN": "b"})
        envs = resolved.envs
        self.assertEqual((envs.values["SITE"], envs.values["TOKEN"]), ("a", "b"))
        self.assertEqual((envs.sources["SITE"], envs.sources["TOKEN"]), (REAL_ENVIRONMENT_SOURCE, REAL_ENVIRONMENT_SOURCE))
        self.assertIn("TOKEN", envs.secrets)

    def test_an_env_missing_from_the_files_and_the_environment_is_left_out(self) -> None:
        self.real_environment_files()
        resolved = resolve_profile(self.launched, None, self.stock, self.home, self.engine, ENGINE_VERSION, self.issues, environ={})
        self.assertNotIn("SITE", resolved.envs.values)
        self.assertNotIn("TOKEN", resolved.envs.values)

    def test_the_envs_alone_are_those_of_the_whole_profile_and_need_no_load_order(self) -> None:
        self.config(self.stock, {"envs": {"REGION": "north"}})
        self.config(self.launched, {"envs": {"SITE": ""}, "secret_envs": ["TOKEN"]})
        project = self.profile("cakes/.profile", {})
        self.config(project, {"envs": {"REGION": "south"}})
        environ = {"SITE": "a", "TOKEN": "b"}
        whole = resolve_profile(self.launched, project, self.stock, self.home, self.engine, ENGINE_VERSION, self.issues, environ=environ).envs
        self.assertEqual(resolve_profile_envs(self.launched, project, self.engine, self.home, self.issues, environ=environ), whole)
        with self.assertRaises(ProfileFolderError):
            resolve_profile_envs(self.home, None, self.engine, self.home, self.issues, environ={})

    def test_a_value_in_a_file_wins_over_the_real_variable(self) -> None:
        self.config(self.launched, {"envs": {"SITE": "x"}})
        resolved = resolve_profile(self.launched, None, self.stock, self.home, self.engine, ENGINE_VERSION, self.issues, environ={"SITE": "a"})
        self.assertEqual(resolved.envs.values["SITE"], "x")

    def test_an_unusable_secret_list_makes_every_env_a_secret(self) -> None:
        self.config(self.stock, {"envs": {"A": "1"}})
        local = self.config(self.launched, {"envs": {"B": "2"}, "secret_envs": "B"}, local=True)
        envs = self.resolve().envs
        self.assertEqual(envs.secrets, frozenset({"A", "B"}))
        self.assertEqual(len(self.issues_from(local)), 1)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
