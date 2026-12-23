"""Tests of the names a profile gives to module folders and of its load order: the mark for the inherited modules, what a whole order loses, and each name that is skipped."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import unittest

from baseline.__tests__.features.profiles.profile_case import ProfileTestCase
from baseline.features.profiles.loaded_modules import REASON_NO_MODULE, REASON_NOT_LISTED, REASON_OFF
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX

# CORE - LOAD ORDER TESTS ---------------------------------------------------------------- #


class LoadOrderTest(ProfileTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.module("modules/till")

    def test_the_mark_stands_for_every_inherited_module_that_the_list_does_not_name(self) -> None:
        cases = (
            (["...", "till"], ["alpha", "beta", "gamma", "till"]),
            (["till", "..."], ["till", "alpha", "beta", "gamma"]),
            (["gamma", "...", "till", "alpha"], ["gamma", "beta", "till", "alpha"]),
        )
        for listed, expected in cases:
            with self.subTest(listed=listed):
                self.launch(modules={"till": "../../modules/till"}, load_order=listed)
                self.assertEqual(self.order(self.resolve()), expected)
                self.assert_issues()

    def test_a_missing_or_empty_list_keeps_the_inherited_order(self) -> None:
        for parts in ({}, {"load_order": None}, {"load_order": []}):
            with self.subTest(parts=parts):
                self.launch(**parts)
                self.assertEqual(self.order(self.resolve()), ["alpha", "beta", "gamma"])
                self.assert_issues()

    def test_a_list_without_the_mark_is_the_whole_order_and_names_what_is_lost_in_one_issue(self) -> None:
        self.launch(modules={"till": "../../modules/till"}, load_order=["till"])
        resolved = self.resolve()
        self.assertEqual((self.order(resolved), [module.folder for module in resolved.modules[1:]]), (["till"], [os.path.join(self.root, "modules", "till")]))
        reasons = {os.path.basename(entry.path): entry.reason for entry in resolved.skipped}
        self.assertEqual(reasons, {"alpha": REASON_NOT_LISTED, "beta": REASON_OFF, "gamma": REASON_NOT_LISTED})
        self.assert_issues("do not load: alpha, gamma")

    def test_a_module_that_the_same_file_turns_off_is_not_named_as_lost(self) -> None:
        self.launch(load_order=["alpha"], configuration={"gamma": {"enabled": False}})
        self.assertEqual(self.order(self.resolve()), ["alpha"])
        self.assert_issues()

    def test_a_second_mark_an_unknown_name_a_repeated_name_and_the_baseline_are_each_skipped_with_an_issue(self) -> None:
        self.launch(load_order=["gamma", "...", "ghost", "gamma", "...", "baseline"])
        self.assertEqual(self.order(self.resolve()), ["gamma", "alpha", "beta"])
        self.assert_issues("ghost is not the name", "gamma is listed twice", "... is listed twice", "baseline is the baseline")

    def test_a_listed_folder_without_a_module_file_is_skipped(self) -> None:
        os.makedirs(os.path.join(self.root, "modules", "empty"))
        self.launch(modules={"empty": "../../modules/empty"}, load_order=["...", "empty"])
        resolved = self.resolve()
        self.assertEqual(self.order(resolved), ["alpha", "beta", "gamma"])
        self.assertIn((REASON_NO_MODULE, os.path.join(self.launched, "profile.json")), [(entry.reason, entry.file) for entry in resolved.skipped])
        self.assert_issues("holds no module.json")

    def test_a_module_that_is_named_and_listed_nowhere_does_not_load(self) -> None:
        self.launch(modules={"till": "../../modules/till"})
        self.assertEqual(self.order(self.resolve()), ["alpha", "beta", "gamma"])
        self.assert_issues("till is named and is in no load order")


# CORE - NAMES TESTS ---------------------------------------------------------------- #


class NamesTest(ProfileTestCase):
    def test_an_inherited_name_given_another_folder_reaches_the_new_one_and_leaves_the_old_in_place(self) -> None:
        other = self.module("modules/alpha")
        self.launch(modules={"alpha": "../../modules/alpha"}, load_order=["alpha", "..."], configuration={"alpha": {"options": {}, "enabled": False}})
        resolved = self.resolve()
        self.assertEqual([(entry.path, entry.enabled) for entry in resolved.entries[1:3]], [(other, False), (os.path.join(self.engine, "modules", "alpha"), True)])
        self.assert_issues("alpha is given another folder")

    def test_a_second_name_of_a_folder_is_an_alias_and_two_in_one_file_are_an_issue(self) -> None:
        self.launch(modules={"first": f"{ENGINE_PATH_PREFIX}modules/alpha"}, load_order=["gamma", "first", "..."])
        self.assertEqual(self.order(self.resolve()), ["gamma", "alpha", "beta"])
        self.assert_issues()
        till = self.module("modules/till")
        self.launch(modules={"till": till, "drawer": "../../modules/till"}, load_order=["...", "drawer"], configuration={"till": {"enabled": False}})
        resolved = self.resolve()
        self.assertEqual((self.order(resolved), resolved.entries[-1].enabled), (["alpha", "beta", "gamma", "till"], False))
        self.assert_issues("till and drawer are both names")

    def test_a_folder_named_in_another_spelling_is_the_same_module(self) -> None:
        till = self.module("modules/till")
        other = os.path.join(self.root, "modules", "TILL")
        if not os.path.exists(other):
            self.skipTest("the disk tells cases apart")
        project = self.profile("cakes/.profile", modules={"drawer": other}, configuration={"drawer": {"enabled": False}})
        self.launch(modules={"till": till}, load_order=["...", "till"])
        resolved = self.resolve(project)
        self.assertEqual([entry.enabled for entry in resolved.entries if os.path.basename(entry.path).lower() == "till"], [False])

    def test_a_name_that_is_no_short_name_is_skipped(self) -> None:
        self.launch(modules={"Not A Name": "../../modules/till"})
        self.resolve()
        self.assert_issues("'Not A Name'")

    def test_a_projects_profile_follows_a_changed_launched_order(self) -> None:
        self.module("cakes/.module")
        project = self.profile("cakes/.profile", modules={"cakes": "../.module"}, load_order=["...", "cakes"])
        self.launch(load_order=["gamma", "alpha", "beta"])
        self.assertEqual(self.order(self.resolve(project)), ["gamma", "alpha", "beta", ".module"])
        self.assert_issues()


if __name__ == "__main__":
    unittest.main()
