"""Tests of following the `extends` of a profile to the engine's own profile."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.__tests__.engine_test_helpers import write_json
from baseline.features.issues.issues import Issues
from baseline.features.profiles.chain import read_chain

# CORE - CHAIN TESTS ---------------------------------------------------------------- #


class ReadChainTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = os.path.abspath(self._temp.name)
        self.home = os.path.join(self.root, "home")
        self.issues = Issues()
        self.stock = self.make("stock", {"name": "stock"})

    def make(self, name: str, data: Optional[dict]) -> str:
        """Make a profile folder, with its profile file when data is given."""
        folder = Path(self.root) / name
        folder.mkdir(parents=True, exist_ok=True)
        if data is not None:
            (folder / "profile.json").write_text(json.dumps(data), encoding="utf-8")
        return str(folder)

    def chain(self, launched: str) -> list:
        """Give the names of the profiles of the launched profile's chain."""
        return [profile.name for profile in read_chain(launched, self.stock, self.home, self.root, self.issues, {}).profiles]

    def test_a_profile_without_extends_builds_on_the_engines_profile(self) -> None:
        self.assertEqual(self.chain(self.make("a", {})), ["stock", "a"])
        self.assertEqual(len(self.issues), 0)

    def test_extends_are_followed_base_first(self) -> None:
        self.make("c", {})
        self.make("b", {"extends": "../c"})
        launched = self.make("a", {"extends": "../b"})
        self.assertEqual(self.chain(launched), ["stock", "c", "b", "a"])

    def test_extending_the_engines_profile_is_not_repeated(self) -> None:
        launched = self.make("a", {"extends": "../stock"})
        self.assertEqual(self.chain(launched), ["stock", "a"])
        self.assertEqual(len(self.issues), 0)

    def test_the_engines_profile_is_its_own_chain(self) -> None:
        self.assertEqual(self.chain(self.stock), ["stock"])

    def test_a_chain_that_comes_back_ends_there_with_a_warning(self) -> None:
        self.make("b", {"extends": "../a"})
        launched = self.make("a", {"extends": "../b"})
        self.assertEqual(self.chain(launched), ["stock", "b", "a"])
        self.assertEqual(len(self.issues), 1)

    def test_a_profile_that_extends_itself_ends_there(self) -> None:
        launched = self.make("a", {"extends": "."})
        self.assertEqual(self.chain(launched), ["stock", "a"])
        self.assertEqual(len(self.issues), 1)

    def test_an_extends_without_a_profile_file_goes_to_the_engines_profile(self) -> None:
        self.make("gone", None)
        launched = self.make("a", {"extends": "../gone"})
        self.assertEqual(self.chain(launched), ["stock", "a"])
        self.assertGreaterEqual(len(self.issues), 1)

    def test_a_chain_goes_on_past_a_missing_profile_to_the_engines_profile_only(self) -> None:
        self.assertEqual(self.chain(self.make("none", None)), ["stock"])
        self.assertGreaterEqual(len(self.issues), 1)

    def test_an_extends_is_filled_from_the_envs_of_the_profiles_read_so_far_only(self) -> None:
        self.make("d", {})
        self.make("c", {"extends": "../{{ENV:LAST}}"})
        self.make("b", {"extends": "../{{ENV:MIDDLE}}"})
        launched = self.make("a", {"extends": "{{ENV:FIRST}}"})
        for name, envs in (("a", {"FIRST": "../b"}), ("b", {"MIDDLE": "c"}), ("d", {"LAST": "d"})):
            write_json(Path(self.root, name, ".local", "env.json"), {"envs": envs})
        self.assertEqual(self.chain(launched), ["stock", "c", "b", "a"])
        self.assertEqual(["LAST is not set" in issue.message for issue in self.issues], [True])


if __name__ == "__main__":
    unittest.main()
