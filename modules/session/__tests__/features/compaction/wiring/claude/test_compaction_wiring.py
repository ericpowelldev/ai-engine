"""Tests of the wiring of the feature `compaction` for Claude: the hook that a wiring run of a temporary profile writes into the settings, on and off, and its command run as the agent runs it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import List, Tuple

from baseline.__tests__.engine_test_helpers import LoadedModule, TemporaryWiring, agent_module_folder, wire_temporary_profile, wiring_file
from baseline.features.modules.declaration import FEATURES_KEY
from baseline.features.modules.module_code import import_module_file
from lib.runs.shell import find_bash

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BRAND = Path(__file__).resolve().parent.name
FEATURE = "compaction"
SETTINGS_FILE_NAME = "settings.json"
TIMEOUT_SECONDS = 30

# VARIABLES ---------------------------------------------------------------- #

CONNECTORS = wiring_file(MODULE_FOLDER, FEATURE, BRAND, "connectors")
SCRIPT = import_module_file(MODULE_FOLDER / "features" / FEATURE / "scripts" / "summary_instructions.py")

# CORE - TESTS ---------------------------------------------------------------- #


class CompactionWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, on: bool) -> Tuple[TemporaryWiring, List[dict]]:
        """Wire the module with the feature on or off, and give the run and the hooks before a compaction of its settings."""
        modules = [LoadedModule(MODULE_FOLDER, options={FEATURES_KEY: {FEATURE: on}}), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(self.root, BRAND, modules)
        self.assertEqual(wiring.result.issues.as_dicts(), [])
        settings = json.loads((wiring.result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        return wiring, settings.get("hooks", {}).get(CONNECTORS.PRE_COMPACT_EVENT, [])

    def run_hook(self, hook: dict) -> subprocess.CompletedProcess:
        """Run the hook's command in a shell with a temporary home, with an event of a compaction on its input."""
        home = str(self.root / "home")
        environment = {**os.environ, "HOME": home, "USERPROFILE": home, "PYTHONDONTWRITEBYTECODE": "1"}
        event = {"hook_event_name": CONNECTORS.PRE_COMPACT_EVENT, "trigger": "manual", "custom_instructions": None}
        return subprocess.run(
            [find_bash(), "-c", hook["hooks"][0]["command"]],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            env=environment,
            timeout=TIMEOUT_SECONDS,
        )

    def test_with_the_feature_on_the_written_hook_prints_the_instructions(self) -> None:
        wiring, hooks = self.wire(True)
        expected = CONNECTORS.pre_compact_hook(str(wiring.engine), str(wiring.result.wired_folder), str(MODULE_FOLDER))
        self.assertEqual(hooks, [expected])
        done = self.run_hook(hooks[0])
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, f"{SCRIPT.SUMMARY_INSTRUCTIONS}\n", ""))

    def test_with_the_feature_off_no_hook_is_written(self) -> None:
        self.assertEqual(self.wire(False)[1], [])

    def test_the_hook_prints_nothing_and_does_not_fail_when_the_engine_is_gone(self) -> None:
        hook = CONNECTORS.pre_compact_hook(str(self.root / "moved-engine"), str(self.root / "wired"), str(MODULE_FOLDER))
        done = self.run_hook(hook)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
