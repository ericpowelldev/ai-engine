"""Tests of one `profile.json` on two machines that differ only in their `.local/env.json`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import unittest

from baseline.__tests__.features.profiles.profile_case import ProfileTestCase
from baseline.features.issues.issues import Issues
from baseline.features.profiles.env_file import read_env_file
from baseline.features.profiles.env_filling import EnvFiller
from baseline.features.profiles.envs import resolve_envs

# CONSTANTS ---------------------------------------------------------------- #

TILL_PATH = "{{ENV:PATH_SHOP}}/till"
WINDOWS_SHOP = "D:/Projects/shop"

# CORE - TESTS ---------------------------------------------------------------- #


class MachinesTest(ProfileTestCase):
    def setUp(self) -> None:
        """Launch one profile that names a module by an env and passes the env to an option."""
        super().setUp()
        self.launch(modules={"till": TILL_PATH}, load_order=["...", "till"], configuration={"alpha": {"options": {"tags": ["{{ENV:PATH_SHOP}}"]}}})

    def test_each_machine_loads_the_module_of_its_own_folder_in_the_same_order(self) -> None:
        for machine in ("laptop", "desktop"):
            with self.subTest(machine=machine):
                till = self.module(f"{machine}/shop/till")
                shop = os.path.dirname(till)
                self.env(self.launched, {"PATH_SHOP": shop})
                resolved = self.resolve()
                self.assert_issues()
                self.assertEqual(self.order(resolved), ["alpha", "beta", "gamma", "till"])
                self.assertEqual(self.loaded(resolved, "till").folder, till)
                self.assertEqual(self.loaded(resolved, "alpha").settings["tags"], [shop])

    def test_a_machine_that_says_it_lacks_the_folder_loads_the_rest_in_silence(self) -> None:
        self.env(self.launched, {"PATH_SHOP": ""})
        resolved = self.resolve()
        self.assert_issues()
        self.assertEqual(self.order(resolved), ["alpha", "beta", "gamma"])

    def test_a_windows_path_is_filled_as_it_is_written(self) -> None:
        issues = Issues()
        file = self.env(self.launched, {"PATH_SHOP": WINDOWS_SHOP})
        env_file = read_env_file(self.launched, issues)
        filler = EnvFiller(resolve_envs([env_file], {}), file, issues)
        with open(os.path.join(self.launched, "profile.json"), encoding="utf-8") as profile:
            stated = json.load(profile)
        self.assertEqual(filler.fill(stated["modules"]["till"], "modules.till"), f"{WINDOWS_SHOP}/till")
        self.assertEqual(filler.fill(stated["configuration"], "configuration")["alpha"]["options"]["tags"], [WINDOWS_SHOP])
        self.assertEqual(len(issues), 0)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
