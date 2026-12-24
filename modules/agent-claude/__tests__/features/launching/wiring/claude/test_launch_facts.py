"""Tests of the launch facts of Claude: a wiring run of a temporary profile that loads this module hands them through the connectors file, in the form the baseline's launching reads."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import profile_parts, write_json, write_stock_profile
from baseline.features.wiring.wire_profile import wire_profile
from baseline.file_names import (
    ENGINE_ROOT,
    ENGINE_VERSION_FILE_NAME,
    LAUNCH_FACTS_PATH,
    PROFILE_FILE_NAME,
)
from baseline.features.launching.launch_facts import read_launch_facts

from .....wiring_test_kit import BRAND, MODULE_FOLDER, PLATFORM

# CORE - LAUNCH FACTS TESTS ---------------------------------------------------------------- #


class LaunchFactsTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.abspath(temp.name))
        self.home = self.root / "home"
        self.home.mkdir()
        self.engine = self.root / "engine"
        self.engine.mkdir()
        shutil.copy(Path(ENGINE_ROOT) / ENGINE_VERSION_FILE_NAME, self.engine / ENGINE_VERSION_FILE_NAME)
        self.stock = write_stock_profile(self.engine)
        self.profile = self.root / "profiles" / "bakery"
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "bakery", **profile_parts([{"path": str(MODULE_FOLDER)}])})

    def test_a_wiring_run_returns_and_writes_the_handed_launch_facts(self) -> None:
        result = wire_profile(
            str(self.profile),
            BRAND,
            engine_root=str(self.engine),
            stock_profile_folder=str(self.stock),
            home_folder=str(self.home),
            platform=PLATFORM,
            environ={},
        )
        self.assertEqual(result.issues.as_dicts(), [])
        facts = result.launch_facts
        self.assertIsNotNone(facts)
        self.assertTrue(facts.program.strip())
        self.assertTrue(facts.config_folder_variable.strip())
        self.assertIsNotNone(facts.desktop)
        self.assertEqual(facts.desktop.variable, facts.config_folder_variable)
        self.assertTrue(facts.desktop.app_label.strip())
        self.assertTrue(facts.desktop.mac_app.strip())
        self.assertTrue(facts.desktop.windows_program.strip())
        written, problem = read_launch_facts(json.loads((result.wired_folder / LAUNCH_FACTS_PATH).read_text(encoding="utf-8")))
        self.assertIsNone(problem)
        self.assertEqual(written, facts)
        self.assertTrue(str(result.wired_folder).startswith(str(self.profile)))


if __name__ == "__main__":
    unittest.main()
