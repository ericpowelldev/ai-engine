"""Tests of the brands that a profile is launched with: the agent modules of its load order, the profile it extends, and the profiles that are never launched."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.__tests__.engine_test_helpers import profile_parts, write_agent_module, write_json, write_stock_profile
from baseline.file_names import MODULE_FILE_NAME, MODULES_FOLDER_NAME, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME
from baseline.features.profiles.brands import agent_brands, brands_of_profile
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX

# CORE - BRANDS TESTS ---------------------------------------------------------------- #


class BrandsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.engine = self.root / "engine"
        self.agent = write_agent_module(self.engine / MODULES_FOLDER_NAME, "brandx")
        self.stock = write_stock_profile(self.engine, [self.stated(self.agent)])

    def stated(self, module: Path) -> str:
        """Give the path of an engine's module as a load order states it."""
        return f"{ENGINE_PATH_PREFIX}{MODULES_FOLDER_NAME}/{module.name}"

    def profile(self, folder_name: str, entries: List[dict], **parts: str) -> Path:
        """Write a profile with a load order of the entries."""
        folder = self.root / "profiles" / folder_name
        write_json(folder / PROFILE_FILE_NAME, {**profile_parts(entries), **parts})
        return folder

    def brands(self, folder: Path) -> List[str]:
        """Give the brands of a profile folder of the temporary engine."""
        return brands_of_profile(str(folder), str(self.root / "home"), str(self.engine))

    def test_a_profile_has_the_brands_of_the_engines_agent_modules_and_of_its_own(self) -> None:
        own = write_agent_module(self.root / "modules", "brandy")
        self.assertEqual(self.brands(self.profile("plain", [])), ["brandx"])
        self.assertEqual(self.brands(self.profile("more", [{"path": str(own)}])), ["brandx", "brandy"])

    def test_an_agent_module_turned_off_gives_no_brand_in_the_profile_and_in_one_that_extends_it(self) -> None:
        self.profile("base", [{"path": self.stated(self.agent), "enabled": False}])
        self.assertEqual(self.brands(self.root / "profiles" / "base"), [])
        self.assertEqual(self.brands(self.profile("above", [], extends="../base")), [])

    def test_the_environment_fills_the_place_of_an_agent_module_and_its_switch(self) -> None:
        own = write_agent_module(self.root / "modules", "brandy")
        folder = self.profile("filled", [{"path": "{{ENV:AGENT_FOLDER}}", "enabled": "{{ENV:AGENT_ON}}"}])
        for on, brands in (("true", ["brandx", "brandy"]), ("false", ["brandx"])):
            environ = {"AGENT_FOLDER": str(own), "AGENT_ON": on}
            self.assertEqual(brands_of_profile(str(folder), str(self.root / "home"), str(self.engine), environ), brands)
        self.assertEqual(brands_of_profile(str(folder), str(self.root / "home"), str(self.engine), {}), ["brandx"])

    def test_a_projects_profile_and_the_engines_own_have_no_brand(self) -> None:
        self.assertEqual(self.brands(self.profile(PROJECT_PROFILE_FOLDER_NAME, [])), [])
        self.assertEqual(self.brands(self.stock), [])

    def test_only_an_agent_module_with_the_wiring_of_its_brand_gives_one(self) -> None:
        modules = self.root / "modules"
        unwired, other = modules / "agent-brandz", modules / "notes"
        write_json(unwired / MODULE_FILE_NAME, {})
        (other / "features" / "notes" / "wiring" / "brandz").mkdir(parents=True)
        self.assertEqual(agent_brands([str(unwired), str(other), str(self.agent), str(self.agent)]), ["brandx"])


if __name__ == "__main__":
    unittest.main()
