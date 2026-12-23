"""Tests of resolving the limits of a profile: which profile wins, the names and the kinds that a profile may state, the envs in a value, and the ranges of the general limits."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import unittest
from typing import Any, Optional

from baseline.__tests__.features.profiles.profile_case import ProfileTestCase
from baseline.features.profiles.named_envs import named_envs, unset_envs
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX
from baseline.features.profiles.resolve import ResolvedProfile

# VARIABLES ---------------------------------------------------------------- #

own_limits = {
    "general": {"body": 100, "hard_cap": 500, "cut_percent": 20, "chars_per_token": 3, "exempt_skills": ["knead"]},
    "notes": {"entry": {"text": 40}},
    "oven": {"loaves": 6},
    "stones": {},
}

# HELPERS ---------------------------------------------------------------- #


def file_of(folder: str) -> str:
    """Give the path of a profile folder's `profile.json`."""
    return os.path.join(folder, "profile.json")


# CORE - LIMITS TEST CASE ---------------------------------------------------------------- #


class LimitsTestCase(ProfileTestCase):
    """The engine's own profile states limits, and loads a module that handles the content-types `notes` and `recipes`, of which it limits only the first."""

    def setUp(self) -> None:
        super().setUp()
        self.module("engine/modules/pantry", content_types={name: {"feature": name} for name in ("notes", "recipes")}, envs={"SAFE": {"secret": True}}, features={"notes": True, "recipes": True})
        self.state_own(own_limits)

    def state_own(self, limits: dict) -> None:
        """Write the engine's own profile with the limits given."""
        names = {"baseline": f"{ENGINE_PATH_PREFIX}baseline", "pantry": f"{ENGINE_PATH_PREFIX}modules/pantry"}
        self.profile("engine/profiles/stock", modules=names, load_order=["pantry"], limits=limits)

    def limited(self, limits: Any, project: Optional[str] = None, **environ: str) -> ResolvedProfile:
        """Resolve the launched profile with the limits it states."""
        self.launch(limits=limits)
        return self.resolve(project, environ)


# CORE - TESTS ---------------------------------------------------------------- #


class LayersTest(LimitsTestCase):
    def test_a_profile_that_states_none_has_the_engines_own_limits_from_its_file(self) -> None:
        resolved = self.resolve()
        self.assertEqual((resolved.limits, resolved.limit_defaults), (own_limits, own_limits))
        self.assertEqual(set(resolved.limit_sources.values()), {file_of(self.stock)})
        self.assertNotIn("stones", resolved.limit_sources)
        self.assert_issues()

    def test_the_later_profile_wins_value_by_value_up_to_a_projects_and_the_engines_own_stay_known(self) -> None:
        base = self.profile("profiles/base", limits={"general": {"body": 90, "exempt_skills": []}, "oven": {"loaves": 5}})
        project = self.profile("cakes/.profile", limits={"notes": {"entry": {"text": 0}}})
        self.launch(extends="../base", limits={"general": {"body": 80}})
        resolved = self.resolve(project)
        self.assertEqual(resolved.limits["general"], {**own_limits["general"], "body": 80, "exempt_skills": []})
        self.assertEqual((resolved.limits["oven"]["loaves"], resolved.limits["notes"]["entry"]["text"]), (5, 0))
        found = {path: resolved.limit_sources[path] for path in ("general.body", "general.hard_cap", "oven.loaves", "notes.entry.text")}
        self.assertEqual(found, {"general.body": file_of(self.launched), "general.hard_cap": file_of(self.stock), "oven.loaves": file_of(base), "notes.entry.text": file_of(project)})
        self.assertEqual(resolved.limit_defaults, own_limits)
        self.assert_issues()

    def test_an_empty_value_or_group_keeps_the_value_before_it(self) -> None:
        resolved = self.limited({"general": {"body": None, "exempt_skills": ""}, "notes": {"entry": {}}, "oven": None})
        self.assertEqual(resolved.limits, own_limits)
        self.assert_issues()


class KindsTest(LimitsTestCase):
    def test_a_value_of_another_kind_is_an_issue_and_the_value_before_it_holds(self) -> None:
        self.profile("profiles/base", limits={"general": {"body": 90}})
        for value in (True, -1, 1.5, "80", [80], {"size": 80}):
            with self.subTest(value=value):
                self.launch(extends="../base", limits={"general": {"body": value}})
                self.assertEqual(self.resolve().limits["general"]["body"], 90)
                self.assert_issues("limits.general.body is not a whole number")
                self.assertEqual([issue.source for issue in self.issues], [file_of(self.launched)])

    def test_a_list_an_object_and_a_group_of_another_kind_are_issues(self) -> None:
        resolved = self.limited({"general": {"exempt_skills": ["knead", 3]}, "notes": {"entry": 4}, "oven": 5})
        self.assertEqual(resolved.limits, own_limits)
        self.assert_issues("limits.general.exempt_skills is not a list", "limits.notes.entry is not an object", "limits.oven is not an object")

    def test_a_section_of_another_kind_is_an_issue(self) -> None:
        self.assertEqual(self.limited([1]).limits, own_limits)
        self.assert_issues("limits is not an object")

    def test_an_own_value_of_the_engine_that_is_no_limit_is_an_issue_too(self) -> None:
        self.state_own({"oven": {"loaves": -1, "trays": 2}, "general": 5})
        self.assertEqual(self.resolve().limits, {"oven": {"trays": 2}})
        self.assert_issues("limits.oven.loaves", "limits.general is not an object")


class NamesTest(LimitsTestCase):
    def test_a_name_that_the_engine_does_not_state_is_an_issue_at_any_depth(self) -> None:
        resolved = self.limited({"general": {"title": 1}, "notes": {"title": 1, "entry": {"title": 1}}, "oven": {"body": 1}, "attic": {"boxes": 1}})
        self.assertEqual(resolved.limits, own_limits)
        self.assert_issues("limits.general.title", "limits.notes.title", "limits.notes.entry.title", "limits.oven.body", "limits.attic")

    def test_a_content_type_may_always_limit_its_body_whole_or_apart_its_description_and_its_always_on_pieces(self) -> None:
        parts = {"body": 1, "body_amended": 4, "description": 2, "always_on": 3}
        resolved = self.limited({"notes": parts, "recipes": parts})
        self.assertEqual((resolved.limits["notes"], resolved.limits["recipes"]), ({**own_limits["notes"], **parts}, parts))
        self.assert_issues()

    def test_a_content_type_that_the_engine_does_not_limit_takes_any_name_for_numbers_and_objects_of_them(self) -> None:
        resolved = self.limited({"recipes": {"steps": 9, "step": {"text": 50}, "title": "long", "words": ["a"], "body": {"text": 1}}})
        self.assertEqual(resolved.limits["recipes"], {"steps": 9, "step": {"text": 50}})
        self.assertEqual(resolved.limit_sources["recipes.step.text"], file_of(self.launched))
        self.assert_issues("limits.recipes.title", "limits.recipes.words", "limits.recipes.body")


class NamedModulesTest(LimitsTestCase):
    def test_a_content_type_of_a_module_that_is_off_or_in_no_order_may_be_limited_and_adds_no_issue_of_its_own(self) -> None:
        self.module("engine/modules/cellar", content_types={"jars": {"feature": "jars"}}, features={"jars": True})
        self.module("engine/modules/attic", content_types={"boxes": {"feature": "boxes"}, "odd": 4}, features={"boxes": True})
        names = {"cellar": f"{ENGINE_PATH_PREFIX}modules/cellar", "attic": f"{ENGINE_PATH_PREFIX}modules/attic", "gone": f"{ENGINE_PATH_PREFIX}modules/gone"}
        self.launch(modules=names, load_order=["...", "cellar"], configuration={"cellar": {"enabled": False}, "pantry": {"enabled": False}}, limits={"jars": {"body": 1}, "boxes": {"body": 2}, "recipes": {"body": 3}})
        resolved = self.resolve()
        self.assertEqual([resolved.limits[name]["body"] for name in ("jars", "boxes", "recipes")], [1, 2, 3])
        found = [issue.message for issue in self.issues]
        self.assertFalse([message for message in found if "limits." in message or "content_types" in message], found)


class EnvsTest(LimitsTestCase):
    def test_an_env_fills_a_limit_and_one_of_the_real_environment_becomes_a_number(self) -> None:
        self.env(self.launched, envs={"LOAVES": 3})
        resolved = self.limited({"oven": {"loaves": "{{ENV:LOAVES}}"}, "general": {"body": "{{ENV:BODY}}"}}, BODY="70")
        self.assertEqual((resolved.limits["oven"]["loaves"], resolved.limits["general"]["body"]), (3, 70))
        self.assert_issues()

    def test_an_env_of_the_real_environment_fills_a_number_where_none_stands_beneath_it(self) -> None:
        stated = {"notes": {"body": "{{ENV:SIZE}}"}, "recipes": {"body": "{{ENV:SIZE}}", "step": {"text": "{{ENV:SIZE}}"}}}
        resolved = self.limited(stated, SIZE="70")
        self.assertEqual((resolved.limits["notes"]["body"], resolved.limits["recipes"]), (70, {"body": 70, "step": {"text": 70}}))
        self.assert_issues()

    def test_a_text_of_the_real_environment_that_is_no_number_is_an_issue_and_fills_nothing(self) -> None:
        self.assertEqual(self.limited({"recipes": {"steps": "{{ENV:SIZE}}"}}, SIZE="many").limits, own_limits)
        self.assert_issues("the env SIZE of the environment is not a number")

    def test_an_env_that_only_a_limit_names_is_a_named_env_that_is_unset_until_stated(self) -> None:
        resolved = self.limited({"oven": {"loaves": "{{ENV:LOAVES}}"}})
        self.assertIn("LOAVES", unset_envs(resolved, named_envs(resolved)))
        self.env(self.launched, envs={"LOAVES": 3})
        resolved = self.resolve()
        self.assertIn("LOAVES", named_envs(resolved))
        self.assertNotIn("LOAVES", unset_envs(resolved, named_envs(resolved)))

    def test_a_secret_never_fills_a_limit(self) -> None:
        self.env(self.launched, envs={"SAFE": 3})
        self.assertEqual(self.limited({"oven": {"loaves": "{{ENV:SAFE}}"}}).limits, own_limits)
        self.assert_issues("limits.oven.loaves: the env SAFE is a secret")


class GeneralRangesTest(LimitsTestCase):
    def test_a_general_limit_outside_its_range_takes_the_engines_own_value_with_an_issue_of_its_file(self) -> None:
        cases = {"hard_cap": (own_limits["general"]["hard_cap"] + 1, 0), "cut_percent": (100,)}
        for name, value in ((name, value) for name, values in cases.items() for value in values):
            with self.subTest(name=name, value=value):
                resolved = self.limited({"general": {name: value}})
                self.assertEqual(resolved.limits, own_limits)
                self.assertEqual(resolved.limit_sources[f"general.{name}"], file_of(self.stock))
                self.assert_issues(f"general.{name}")
                self.assertEqual([issue.source for issue in self.issues], [file_of(self.launched)])

    def test_a_profile_may_lower_the_hard_cap(self) -> None:
        lower = own_limits["general"]["hard_cap"] - 1
        self.assertEqual(self.limited({"general": {"hard_cap": lower}}).limits["general"]["hard_cap"], lower)
        self.assert_issues()

    def test_an_engine_without_a_hard_cap_takes_any(self) -> None:
        self.state_own({"general": {"hard_cap": 0}})
        self.assertEqual(self.limited({"general": {"hard_cap": 9000}}).limits["general"]["hard_cap"], 9000)
        self.assert_issues()


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
