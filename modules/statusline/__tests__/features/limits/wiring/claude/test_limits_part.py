"""Tests of the group `limits` as a part for the status line: a status line of a fixture module takes it with this module's own line off, and runs its command as an agent runs a status line."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import platform
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile, wiring_file
from baseline.features.launching.machine import machine_platform

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
BRAND = "claude"
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "limits" / "wiring" / BRAND / "crumb-line"
TIMEOUT_SECONDS = 60
COLOR_CODE = re.compile(r"\033\[[0-9;]*m")

# VARIABLES ---------------------------------------------------------------- #

LIMITS_PART = wiring_file(MODULE_FOLDER, "limits", BRAND, "limits_part")

# CORE - TESTS ---------------------------------------------------------------- #


class LimitsPartTest(unittest.TestCase):
    def test_a_status_line_of_another_module_shows_the_figures_with_the_stock_line_off(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        modules = [LoadedModule(FIXTURE_MODULE), LoadedModule(MODULE_FOLDER, options={"features": {"line": False}}), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(root, BRAND, modules, profile_name="bakery", platform=machine_platform(platform.system()))
        self.assertEqual(wiring.result.issues.as_dicts(), [])
        commands = json.loads((wiring.result.wired_folder / "crumb-line.json").read_text(encoding="utf-8"))
        agent_input = json.dumps({"context_window": {"used_percentage": 20, "context_window_size": 200000, "current_usage": {"input_tokens": 1000}}})
        environment = {"HOME": str(wiring.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        done = subprocess.run(["bash", "-c", commands[LIMITS_PART.PART_NAME]], input=agent_input, capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(COLOR_CODE.sub("", done.stdout), "CTX 20% (1k/200k)\n")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
