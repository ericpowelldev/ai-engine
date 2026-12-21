"""Tests of the status line of a Claude session: a wiring run of a temporary profile that loads a fixture module handing a part for the status line, this module, and the brand's agent module, on a temporary engine root and a temporary home, then the handed status line run as the agent runs it, through the entry script of that engine root, with a sample of Claude's input."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile
from baseline.launching.path_entry import machine_platform
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
MODULE_NAME = path_key(MODULE_FOLDER)
FIXTURE_NAME = "oven-gauge"
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude" / FIXTURE_NAME
SETTINGS_FILE_NAME = "settings.json"
SESSION_ID = "session-1"
TIMEOUT_SECONDS = 60
COLOR_CODE = re.compile(r"\033\[[0-9;]*m")
NON_BREAKING_SPACE = "\u00a0"

# HELPERS ---------------------------------------------------------------- #


def load_file(path: Path, name: str):
    """Import a file by its path, writing no bytecode into the module's folder."""
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


def plain(text: str) -> str:
    """Give a text without color codes, with plain spaces."""
    return COLOR_CODE.sub("", text).replace(NON_BREAKING_SPACE, " ")


# VARIABLES ---------------------------------------------------------------- #

STATUS_LINE_SETTING = load_file(WIRING_FOLDER / "status_line_setting.py", "session_status_line_setting")
STATUS_ADAPTER = load_file(WIRING_FOLDER / "status_adapter.py", "session_status_line_adapter")

# CORE - TESTS ---------------------------------------------------------------- #


class StatusLineWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(os.path.realpath(temporary.name))
        modules = [LoadedModule(FIXTURE_MODULE), LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(cls.root, BRAND, modules, profile_name="bakery", platform=machine_platform(platform.system()))
        cls.home, cls.engine, cls.result = wiring.home, wiring.engine, wiring.result
        cls.settings = json.loads((cls.result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))

    def run_status_line(self, agent_input: str, columns: str) -> str:
        """Run the handed status line as the agent runs it, in a session with no session variable, and give its output."""
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1", STATUS_ADAPTER.COLUMNS_VARIABLE: columns}
        command = self.settings[STATUS_LINE_SETTING.STATUS_LINE_KEY]["command"]
        done = subprocess.run(["bash", "-c", command], input=agent_input, capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout

    # The Wiring Run //

    def test_the_wiring_has_no_issue_and_hands_the_status_line_setting(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), [])
        parts_file = self.result.wired_folder / STATUS_LINE_SETTING._parts_file_module().parts_file_path(MODULE_NAME)
        command = STATUS_LINE_SETTING.status_line_command(str(self.engine), str(self.result.wired_folder), MODULE_NAME, str(parts_file))
        self.assertEqual(self.settings[STATUS_LINE_SETTING.STATUS_LINE_KEY], STATUS_LINE_SETTING.status_line_settings(command)[STATUS_LINE_SETTING.STATUS_LINE_KEY])

    # The Status Line //

    def test_the_status_line_shows_the_folder_the_model_and_the_handed_group_from_claudes_input(self) -> None:
        agent_input = json.dumps(
            {
                "session_id": SESSION_ID,
                "cwd": str(self.root),
                "workspace": {"current_dir": str(self.root / "bakery")},
                "model": {"display_name": "Large"},
                "effort": {"level": "high"},
            }
        )
        wide = self.run_status_line(agent_input, "200")
        self.assertEqual(plain(wide), "bakery   Large (High)   Oven session-1 fed\n")
        narrow = self.run_status_line(agent_input, "20")
        self.assertEqual(plain(narrow).splitlines(), ["bakery", "Large (High)", "Oven session-1 fed"])

    def test_input_that_is_no_object_shows_the_handed_group_only(self) -> None:
        self.assertEqual(plain(self.run_status_line("not json", "200")), "Oven none fed\n")


if __name__ == "__main__":
    unittest.main()
