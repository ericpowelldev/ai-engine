"""Tests of the envs of a profile: the merged files, what is not set, empty, or from the real environment, the secrets, and the filling of each value of a profile."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from baseline.__tests__.engine_test_helpers import write_json
from baseline.__tests__.features.profiles.profile_case import ProfileTestCase
from baseline.features.issues.issues import Issues
from baseline.features.profiles.envs import REAL_ENVIRONMENT_SOURCE
from baseline.features.profiles.resolve import read_named_profile, resolve_profile_envs
from lib.documents.value_text import value_text

# CORE - ENVS TESTS ---------------------------------------------------------------- #


class EnvsTest(ProfileTestCase):
    def test_the_files_merge_with_their_types_and_no_empty_value_replaces(self) -> None:
        base = self.profile("profiles/base")
        self.launch(extends="../base")
        project = self.profile("cakes/.profile")
        below = self.env(base, {"SITE": "a", "MODE": "plain", "COUNT": 3, "GONE": None})
        self.env(self.launched, {"SITE": "b", "MODE": "", "OPEN": True}, {"KEY": "x"})
        last = self.env(project, {"SITE": "c", "COUNT": None, "GONE": ""})
        envs = self.resolve(project).envs
        self.assertEqual(envs.values, {"SITE": "c", "MODE": "plain", "COUNT": 3, "OPEN": True, "KEY": "x", "GONE": ""})
        self.assertEqual((envs.sources["SITE"], envs.sources["COUNT"], envs.secrets), (last, below, {"KEY"}))
        self.assertEqual([value_text(envs.values[name]) for name in ("OPEN", "COUNT", "SITE")], ["true", "3", "c"])

    def test_the_real_environment_gives_what_is_not_set_or_empty_and_never_replaces(self) -> None:
        self.module("engine/modules/gamma", envs={"LISTED": {"description": "x"}})
        self.env(self.launched, {"NULL": None, "EMPTY": "", "STATED": "file"}, {"KEY": None})
        environ = dict.fromkeys(("NULL", "EMPTY", "STATED", "KEY", "LISTED"), "real")
        envs = self.resolve(environ=environ).envs
        self.assertEqual(envs.values, {**environ, "STATED": "file"})
        self.assertEqual({name for name, source in envs.sources.items() if source == REAL_ENVIRONMENT_SOURCE}, set(environ) - {"STATED"})
        without = self.resolve().envs
        self.assertEqual((without.values, without.value_of("NULL"), without.value_of("EMPTY")), ({"EMPTY": "", "STATED": "file"}, None, ""))

    def test_a_file_of_another_form_is_an_issue(self) -> None:
        file = self.env(self.launched)
        write_json(file, {"envs": {"LIST": [1], "GOOD": 1}, "secrets": ["KEY"], "others": []})
        self.assertEqual(self.resolve().envs.values, {"GOOD": 1})
        self.assert_issues("LIST", "secrets is not an object", "others")
        write_json(file, [])
        self.resolve()
        self.assert_issues("env.json")

    def test_the_envs_alone_are_those_that_the_files_state(self) -> None:
        self.env(self.launched, {"SITE": "a"}, {"KEY": "x"})
        alone = resolve_profile_envs(self.launched, None, self.engine, self.home, Issues(), environ={})
        self.assertEqual((alone.values, alone.secrets), ({"SITE": "a", "KEY": "x"}, {"KEY"}))


# CORE - FILLING TESTS ---------------------------------------------------------------- #


class FillingTest(ProfileTestCase):
    def test_each_value_of_a_profile_is_filled_with_its_type(self) -> None:
        self.module("modules/till")
        self.env(self.launched, {"FOLDER": f"{self.root}/modules", "NAME": "till", "OFF": False, "ON": True, "SIZE": 9, "TAG": "b"})
        options = {"size": "{{ENV:SIZE}}", "tags": ["{{ENV:TAG}}", "{{ENV:SIZE}} of {{ENV:TAG}}, {{ENV:ON}}", {"deep": "{{ENV:SIZE}}"}]}
        self.launch(
            modules={"till": "{{ENV:FOLDER}}/till"},
            load_order=["{{ENV:NAME}}", "..."],
            configuration={"gamma": {"enabled": "{{ENV:OFF}}"}, "alpha": {"features": {"horn": "{{ENV:ON}}"}, "options": options}},
        )
        resolved = self.resolve()
        alpha = self.loaded(resolved, "alpha")
        self.assertEqual(self.order(resolved), ["till", "alpha", "beta", "gamma"])
        self.assertFalse(resolved.entries[-1].enabled)
        self.assertEqual((alpha.settings["size"], alpha.settings["tags"]), (9, ["b", "9 of b, true", {"deep": 9}]))
        self.assertTrue(alpha.features["horn"])
        self.assert_issues()

    def test_a_name_without_a_value_is_the_folders_and_a_secret_is_never_filled_in(self) -> None:
        self.launch(name="{{ENV:SHOP}}", description="Daily work of {{ENV:SHOP}}.")
        self.env(self.launched, {"SHOP": "buns"})
        profile = self.resolve().profile
        self.assertEqual((profile.name, profile.description), ("buns", "Daily work of buns."))
        self.env(self.launched, {"SHOP": ""})
        profile = self.resolve().profile
        self.assertEqual((profile.name, profile.description), ("bakery", ""))
        self.assert_issues()
        self.env(self.launched, secrets={"SHOP": "hidden"})
        self.assertEqual(self.resolve().profile.name, "bakery")
        self.assert_issues(*["name: the env SHOP is a secret", "description: the env SHOP is a secret"])

    def test_the_name_and_description_are_filled_from_the_envs_of_the_whole_chain_and_a_project_changes_only_its_own(self) -> None:
        base = self.profile("profiles/base", name="{{ENV:SHOP}}")
        self.env(base, {"SHOP": "bread"})
        self.launch(extends="../base", name="{{ENV:SHOP}}")
        self.env(self.launched, {"SHOP": "buns"})
        project = self.profile("cakes/.profile", name="{{ENV:SHOP}}")
        self.env(project, {"SHOP": "cakes"})
        resolved = self.resolve(project)
        self.assertEqual([profile.name for profile in (*resolved.chain[1:], resolved.project_profile)], ["buns", "buns", "cakes"])
        named = read_named_profile(self.launched, Issues(), engine_root=self.engine, home_folder=self.home, environ={})
        self.assertEqual(named.name, resolved.profile.name)

    def test_a_secret_that_only_a_base_file_or_a_module_names_is_refused_in_a_name(self) -> None:
        base = self.profile("profiles/base")
        self.env(base, secrets={"BASE_KEY": None})
        self.module("engine/modules/gamma", envs={"MODULE_KEY": {"description": "x", "secret": True}})
        self.launch(extends="../base", name="{{ENV:BASE_KEY}}", description="{{ENV:MODULE_KEY}}")
        self.env(self.launched, {"BASE_KEY": "hidden", "MODULE_KEY": "hidden"})
        profile = self.resolve().profile
        self.assertEqual((profile.name, profile.description), ("bakery", ""))
        self.assert_issues("name: the env BASE_KEY is a secret", "description: the env MODULE_KEY is a secret")

    def test_an_extends_filled_before_a_base_file_named_its_env_a_secret_is_reported(self) -> None:
        base = self.profile("profiles/base")
        self.env(base, secrets={"FOLDER": None})
        self.env(self.launched, {"FOLDER": ".."})
        self.launch(extends="{{ENV:FOLDER}}/base")
        self.resolve()
        self.assert_issues("extends: the env FOLDER is a secret")

    def assert_nothing_filled(self) -> None:
        """Check that each value that names the env is left out, and that the rest of the profile holds."""
        resolved = self.resolve()
        alpha = self.loaded(resolved, "alpha")
        self.assertEqual(self.order(resolved), ["gamma", "alpha", "beta"])
        self.assertTrue(resolved.entries[1].enabled)
        self.assertEqual((alpha.settings["size"], alpha.settings["tags"], alpha.settings["loud"], alpha.features["horn"]), (1, ["a"], True, False))

    def test_an_empty_env_leaves_its_values_out_in_silence_and_one_not_set_or_secret_with_an_issue_each(self) -> None:
        self.launch(
            modules={"till": "{{ENV:X}}/till"},
            load_order=["gamma", "{{ENV:X}}", "till", "..."],
            configuration={
                "till": {"enabled": False},
                "gamma": {"enabled": "{{ENV:X}}"},
                "alpha": {"features": {"horn": "{{ENV:X}}"}, "options": {"size": "{{ENV:X}}", "tags": ["b", {"c": "{{ENV:X}}", "d": 1}], "loud": True}},
            },
        )
        self.env(self.launched, {"X": ""})
        self.assert_nothing_filled()
        self.assert_issues()
        self.env(self.launched, {"X": None})
        self.assert_nothing_filled()
        self.assert_issues(*["X is not set"] * 6)
        self.env(self.launched, secrets={"X": "hidden"})
        self.assert_nothing_filled()
        self.assert_issues(*["X is a secret"] * 6)
        self.assertFalse(any("hidden" in issue.message for issue in self.issues))

    def test_a_path_without_a_value_keeps_the_inherited_folder_of_its_name(self) -> None:
        self.env(self.launched, {"X": ""})
        self.launch(modules={"alpha": "{{ENV:X}}"}, load_order=["gamma", "beta", "alpha"])
        self.assertEqual(self.order(self.resolve()), ["gamma", "beta", "alpha"])
        self.assert_issues()

    def test_a_secret_that_only_a_module_declares_is_refused_in_an_option_and_reported_where_it_was_filled_before(self) -> None:
        self.module("engine/modules/gamma", envs={"KEY": {"description": "x", "secret": True}})
        self.env(self.launched, {"KEY": "alpha"})
        self.launch(load_order=["{{ENV:KEY}}", "..."], configuration={"alpha": {"options": {"tags": ["{{ENV:KEY}}"]}}})
        resolved = self.resolve()
        self.assertEqual((self.loaded(resolved, "alpha").settings["tags"], resolved.envs.secrets), (["a"], {"KEY"}))
        self.assert_issues("tags: the env KEY is a secret", "load_order: the env KEY is a secret and was filled in")

    def test_a_text_of_the_real_environment_takes_the_type_of_the_value_it_replaces(self) -> None:
        options = {"size": "{{ENV:SIZE}}", "loud": "{{ENV:ON}}", "tags": ["{{ENV:SIZE}}"]}
        self.launch(configuration={"gamma": {"enabled": "{{ENV:OFF}}"}, "alpha": {"features": {"horn": "{{ENV:ON}}"}, "options": options}})
        resolved = self.resolve(environ={"OFF": "false", "ON": "True", "SIZE": "12"})
        alpha = self.loaded(resolved, "alpha")
        self.assertEqual((alpha.settings["size"], alpha.settings["loud"], alpha.settings["tags"], alpha.features["horn"]), (12, True, ["12"], True))
        self.assertFalse(resolved.entries[-1].enabled)
        self.assert_issues()
        alpha = self.loaded(self.resolve(environ={"OFF": "0", "ON": "yes", "SIZE": "big"}), "alpha")
        self.assertEqual((alpha.settings["size"], alpha.settings["loud"], alpha.features["horn"]), (1, False, False))
        self.assert_issues("gamma.enabled", "horn", "size", "loud")

    def test_a_number_too_large_to_check_is_no_number_and_a_path_with_a_null_character_is_skipped(self) -> None:
        self.env(self.launched, {"PATH_TILL": f"{self.root}\0till"})
        self.launch(modules={"till": "{{ENV:PATH_TILL}}"}, load_order=["till", "..."], configuration={"alpha": {"options": {"size": "{{ENV:SIZE}}"}}})
        resolved = self.resolve(environ={"SIZE": "9" * 400})
        self.assertEqual((self.order(resolved), self.loaded(resolved, "alpha").settings["size"]), (["alpha", "beta", "gamma"], 1))
        self.assert_issues("modules.till is not the path", "size")


if __name__ == "__main__":
    unittest.main()
