"""Tests of wiring a temporary profile that loads worker-limits and the agent module of the brand Claude, on a temporary engine root and a temporary home: the handed hooks in the settings file, the settings file of the limits, the issues of each wiring, and the hooks run through the entry script on a fixture transcript."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from baseline.connectors.wiring_load import PHASE_READ, load_wiring
from baseline.issues.issues import Issues
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
MODULE_NAME = MODULE_FOLDER.name
# The profile lists this module under an entry name of its own, so that its files and scripts are found by the entry name alone.
ENTRY_NAME = "tool-limits"
BRAND = WIRING_FOLDER.name
SESSION_TRANSCRIPT = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude" / "sess1.jsonl"
SESSION_ID = "sess1"
WORKER_ID = "a1"
SETTINGS_FILE_NAME = "settings.json"
TIMEOUT_SECONDS = 30

# HELPERS ---------------------------------------------------------------- #


def limit_hooks_file():
    """Load this module's wiring for the brand and give its file of the hooks."""
    wirings = load_wiring([SimpleNamespace(name=MODULE_NAME, folder=str(MODULE_FOLDER))], BRAND, Issues())
    connectors = [connector for connector in wirings[0].connectors[PHASE_READ] if connector.folder == BRAND]
    return importlib.import_module(connectors[0].function.__module__)


def commands_of(settings: dict, event: str) -> List[str]:
    """Give every command that the settings file's hooks run on an event."""
    return [hook["command"] for group in settings.get("hooks", {}).get(event, []) for hook in group["hooks"]]


def group_of_command(settings: dict, event: str, command: str) -> Optional[dict]:
    """Give the group of an event whose hook runs a command, or None."""
    for group in settings.get("hooks", {}).get(event, []):
        if any(hook["command"] == command for hook in group["hooks"]):
            return group
    return None


# VARIABLES ---------------------------------------------------------------- #

LIMIT_HOOKS = limit_hooks_file()
LIMIT_SETTINGS = LIMIT_HOOKS.LIMIT_SETTINGS

# CORE - TESTS ---------------------------------------------------------------- #


class LimitsWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, settings: dict, with_agent_module: bool = True) -> WireProfileResult:
        """Wire a profile that loads this module under its entry name, and the agent module unless told not to, with the given settings of this module."""
        modules = [LoadedModule(MODULE_FOLDER, name=ENTRY_NAME, settings=settings)]
        if with_agent_module:
            modules.append(LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False}))
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="orchard")
        self.home, self.engine = wiring.home, wiring.engine
        return wiring.result

    def command(self, result: WireProfileResult, script: str, with_wired_folder: bool = True) -> str:
        """Give the command that a hook of a script of this module runs."""
        arguments = [str(result.wired_folder)] if with_wired_folder else []
        return run_line(str(self.engine), result.wired_folder, ENTRY_NAME, script, arguments)

    def written_settings(self, result: WireProfileResult) -> dict:
        """Read the agent's settings file of the wired folder."""
        return json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))

    def run_hook(self, result: WireProfileResult, command: str, event: dict) -> subprocess.CompletedProcess:
        """Run a hook's command through the entry script of the temporary engine root, in a session with no session variable."""
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(["bash", "-c", command], input=json.dumps(event), capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)

    # The Wiring //

    def test_the_hooks_and_the_settings_file_are_written_with_only_the_listed_issue(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        settings = self.written_settings(result)
        guard = group_of_command(settings, LIMIT_HOOKS.BEFORE_TOOL_EVENT, self.command(result, LIMIT_HOOKS.GUARD_SCRIPT, with_wired_folder=False))
        self.assertEqual(guard["matcher"], LIMIT_HOOKS.LAUNCH_MATCHER)
        turn = group_of_command(settings, LIMIT_HOOKS.BEFORE_TOOL_EVENT, self.command(result, LIMIT_HOOKS.TURN_LIMIT_SCRIPT))
        self.assertNotIn("matcher", turn)
        for event in LIMIT_HOOKS.AFTER_TOOL_EVENTS:
            self.assertIn(self.command(result, LIMIT_HOOKS.TOKEN_LIMIT_SCRIPT), commands_of(settings, event))
        limits = LIMIT_SETTINGS.read_limit_settings(result.wired_folder, ENTRY_NAME)
        self.assertTrue(Path(limits[LIMIT_SETTINGS.TRANSCRIPT_READER_KEY]).is_file())
        self.assertFalse((result.wired_folder / MODULE_NAME).exists())

    def test_a_guard_turned_off_and_no_turn_limit_leave_only_the_soft_token_limit(self) -> None:
        result = self.wire({"guard": False, "turn_limit": 0})
        self.assertEqual(result.issues.as_dicts(), [])
        settings = self.written_settings(result)
        ours = [command for command in commands_of(settings, LIMIT_HOOKS.BEFORE_TOOL_EVENT) if ENTRY_NAME in command]
        self.assertEqual(ours, [])
        self.assertIn(self.command(result, LIMIT_HOOKS.TOKEN_LIMIT_SCRIPT), commands_of(settings, LIMIT_HOOKS.AFTER_TOOL_EVENTS[0]))

    def test_an_unusable_option_wires_no_limit(self) -> None:
        result = self.wire({"tier_limits": {"huge": {"turn_limit": 3}}})
        extra = result.issues.as_dicts()
        self.assertEqual(len(extra), 1)
        self.assertFalse((result.wired_folder / LIMIT_SETTINGS.settings_path(ENTRY_NAME)).exists())
        settings = self.written_settings(result) if (result.wired_folder / SETTINGS_FILE_NAME).exists() else {}
        self.assertFalse(any(ENTRY_NAME in command for event in settings.get("hooks", {}) for command in commands_of(settings, event)))

    def test_without_a_transcript_reader_only_the_guard_is_handed(self) -> None:
        result = self.wire({}, with_agent_module=False)
        sources = [issue["source"] for issue in result.issues.as_dicts()]
        self.assertEqual(sources, [f"module {ENTRY_NAME}", f"handoff {LIMIT_HOOKS.SETTINGS_HANDOFF}"])
        self.assertFalse((result.wired_folder / LIMIT_SETTINGS.settings_path(ENTRY_NAME)).exists())

    # The Hooks Through The Entry Script //

    def test_the_hooks_block_a_worker_and_note_a_step_once_on_a_fixture_transcript(self) -> None:
        result = self.wire({"soft_token_limit": 300, "soft_token_step": 1000, "turn_limit": 2})
        worker_event = {"session_id": SESSION_ID, "agent_id": WORKER_ID, "agent_type": "worker-md", "transcript_path": str(SESSION_TRANSCRIPT)}
        guard = self.command(result, LIMIT_HOOKS.GUARD_SCRIPT, with_wired_folder=False)
        blocked = self.run_hook(result, guard, worker_event)
        self.assertEqual(blocked.returncode, 2)
        self.assertTrue(blocked.stderr.strip())
        main_event = {key: value for key, value in worker_event.items() if key not in ("agent_id", "agent_type")}
        self.assertEqual(self.run_hook(result, guard, main_event).returncode, 0)
        turn = self.run_hook(result, self.command(result, LIMIT_HOOKS.TURN_LIMIT_SCRIPT), worker_event)
        self.assertEqual(turn.returncode, 2)
        token_command = self.command(result, LIMIT_HOOKS.TOKEN_LIMIT_SCRIPT)
        after_event = dict(worker_event, hook_event_name=LIMIT_HOOKS.AFTER_TOOL_EVENTS[0])
        noted = self.run_hook(result, token_command, after_event)
        self.assertEqual((noted.returncode, noted.stderr), (0, ""))
        output = json.loads(noted.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], LIMIT_HOOKS.AFTER_TOOL_EVENTS[0])
        self.assertIn("305", output["additionalContext"])
        self.assertEqual(self.run_hook(result, token_command, after_event).stdout, "")


if __name__ == "__main__":
    unittest.main()
