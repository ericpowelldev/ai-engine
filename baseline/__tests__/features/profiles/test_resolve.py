"""Tests of resolving a profile: the chain and a project's profile, the skipped entries, the baseline, and the settings with their sources and their issues."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import unittest

from baseline.__tests__.engine_test_helpers import write_json
from baseline.__tests__.features.profiles.profile_case import ProfileTestCase
from baseline.features.profiles.loaded_modules import REASON_OFF, REASON_UNREADABLE
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX

# HELPERS ---------------------------------------------------------------- #


def profile_file_of(folder: str) -> str:
    """Give the path of a profile folder's `profile.json`."""
    return os.path.join(folder, "profile.json")


# CORE - CHAIN TESTS ---------------------------------------------------------------- #


class ChainTest(ProfileTestCase):
    def test_names_and_order_go_down_the_chain_and_a_projects_extends_is_ignored(self) -> None:
        self.module("modules/recipes")
        self.module("modules/other")
        self.module("cakes/.module")
        base = self.profile("profiles/base", modules={"recipes": "../../modules/recipes"}, load_order=["recipes", "..."])
        other = self.profile("profiles/other", modules={"other": "../../modules/other"}, load_order=["...", "other"])
        project = self.profile("cakes/.profile", extends=other, modules={"cakes": "../.module"}, load_order=["...", "cakes"])
        self.launch(extends="../base", configuration={"recipes": {"enabled": False}})
        resolved = self.resolve(project)
        self.assertEqual([profile.folder for profile in resolved.chain], [self.stock, base, self.launched])
        self.assertEqual((resolved.profile.folder, resolved.project_profile.folder), (self.launched, project))
        self.assertEqual(self.order(resolved), ["recipes", "alpha", "beta", "gamma", ".module"])
        self.assertEqual([os.path.basename(module.folder) for module in resolved.modules[1:]], ["alpha", "gamma", ".module"])
        self.assert_issues()

    def test_entries_that_do_not_load_are_skipped_with_their_reason_and_file(self) -> None:
        broken = os.path.join(self.root, "modules", "broken")
        write_json(os.path.join(broken, "module.json"), ["not", "an", "object"])
        self.launch(modules={"broken": "../../modules/broken"}, load_order=["...", "broken"])
        reasons = {os.path.basename(entry.path): (entry.reason, entry.file) for entry in self.resolve().skipped}
        self.assertEqual(reasons, {"beta": (REASON_OFF, profile_file_of(self.stock)), "broken": (REASON_UNREADABLE, os.path.join(broken, "module.json"))})

    def test_two_modules_with_one_label_both_load(self) -> None:
        self.module("modules/one/till")
        self.module("modules/two/till")
        self.launch(modules={"first": "../../modules/one/till", "second": "../../modules/two/till"}, load_order=["...", "first", "second"])
        self.assertEqual([module.label for module in self.resolve().modules[-2:]], ["till", "till"])
        self.assert_issues()


# CORE - BASELINE TESTS ---------------------------------------------------------------- #


class BaselineTest(ProfileTestCase):
    def test_a_profile_sets_the_options_of_the_baseline_and_nothing_else_of_it(self) -> None:
        self.launch(configuration={"baseline": {"enabled": False, "features": {"till": False}, "options": {"tone": "warm"}}})
        baseline = self.resolve().modules[0]
        self.assertEqual((baseline.settings["tone"], baseline.features, baseline.entry.enabled), ("warm", {"till": True}, True))
        self.assert_issues("configuration.baseline.enabled is ignored", "configuration.baseline.features is ignored")


# CORE - SETTINGS TESTS ---------------------------------------------------------------- #


class SettingsTest(ProfileTestCase):
    def test_options_merge_from_the_defaults_through_every_file_in_order(self) -> None:
        base = self.profile("profiles/base", configuration={"alpha": {"options": {"size": 5, "tags": ["base"]}}})
        project = self.profile("cakes/.profile", configuration={"alpha": {"options": {"size": 7, "tags": ""}}})
        self.launch(extends="../base", configuration={"alpha": {"options": {"size": 4}}})
        alpha = self.loaded(self.resolve(project), "alpha")
        self.assertEqual((alpha.settings["size"], alpha.settings["tags"]), (7, ["base"]))
        self.assertEqual((alpha.setting_sources["size"], alpha.setting_sources["tags"]), (profile_file_of(project), profile_file_of(base)))
        self.assertEqual(alpha.setting_sources["loud"], os.path.join(alpha.folder, "module.json"))
        self.assert_issues()

    def test_a_profile_switches_the_features_that_the_module_lists_and_each_other_switch_is_an_issue(self) -> None:
        self.profile("profiles/base", configuration={"alpha": {"features": {"horn": True, "bell": False}}})
        self.launch(extends="../base", configuration={"alpha": {"features": {"bell": True, "horn": "no", "drawer": True}}})
        alpha = self.loaded(self.resolve(), "alpha")
        self.assertEqual(alpha.features, {"bell": True, "horn": True})
        self.assertEqual(alpha.setting_sources["features.bell"], profile_file_of(self.launched))
        self.assert_issues("horn is not true or false", "drawer is not a feature")

    def test_each_unknown_name_field_and_option_and_each_part_of_another_form_is_an_issue(self) -> None:
        self.module("engine/modules/gamma", features={"bell": True, "horn": True}, options={"bell": {"volume": 1}, "horn": {"pitch": 1}})
        self.launch(configuration={
            "ghost": {"enabled": False},
            "alpha": {"enabled": "yes", "after": "beta", "options": {"sise": 2, "features": {}}, "features": False},
            "beta": [1],
            "gamma": {"options": {"bell": {"volume": 2, "oops": 1}, "horn": 5}},
        })
        resolved = self.resolve()
        self.assertEqual(self.loaded(resolved, "gamma").settings["bell"]["volume"], 2)
        self.assertEqual(self.loaded(resolved, "gamma").settings["horn"], {"pitch": 1})
        self.assert_issues(
            "ghost is not the name",
            "alpha.after is not a field",
            "alpha.enabled is not true or false",
            "features is no option",
            "alpha.features is not an object",
            "sise is not an option",
            "configuration.beta is not an object",
            "bell.oops is not an option",
            "horn holds the options of a feature",
        )

    def test_a_features_folder_that_the_module_does_not_list_is_an_issue(self) -> None:
        for name in ("count", "__pycache__", ".hidden"):
            os.makedirs(os.path.join(self.engine, "modules", "alpha", "features", name))
        self.resolve()
        self.assert_issues("features/count/")


if __name__ == "__main__":
    unittest.main()
