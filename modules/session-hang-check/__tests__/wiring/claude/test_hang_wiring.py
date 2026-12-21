"""Tests of the hang check's wiring for Claude: a wiring run of a temporary profile that loads this module and the brand's agent module, on a temporary engine root and a temporary home; the watcher run through the wake adapter as Claude runs the hook; and the reading of the hooks' input."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from baseline.file_names import LOCAL_FOLDER_NAME, STATE_FOLDER_NAME
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.names.names import path_key

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
HANG_FOLDER = MODULE_FOLDER / "utils" / "hang"

hang_settings = load_python_file(HANG_FOLDER / "hang_settings.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

MODULE_NAME = path_key(MODULE_FOLDER)
BRAND = WIRING_FOLDER.name
FIXTURES = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude"
WATCHER_FILE = WIRING_FOLDER / "hang_watcher.py"
DEFAULTS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]
SETTINGS_FILE_NAME = "settings.json"
HOOK_EVENTS = ("SessionStart", "Stop", "SubagentStart", "SubagentStop")
SESSION_ID = "session-1"
TIMEOUT_SECONDS = 30
# Waits short enough that a watcher run as Claude runs it wakes the session within a second.
QUICK_WAITS = {"give_up_seconds": 5, "hang_seconds": 0.3}

# HELPERS ---------------------------------------------------------------- #


def watcher_handlers(settings: dict, event: str) -> List[dict]:
    """List the handlers of an event's hook that run this module's watcher."""
    entries = settings.get("hooks", {}).get(event, [])
    return [hook for entry in entries for hook in entry["hooks"] if str(WATCHER_FILE) in hook["command"]]


def watcher_file():
    """Load the watcher file as the wake adapter loads it, writing no bytecode into the module's folder."""
    spec = importlib.util.spec_from_file_location("hang_watcher_under_test", WATCHER_FILE)
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


# CORE - TESTS ---------------------------------------------------------------- #


class HangWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, settings: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        modules = [LoadedModule(MODULE_FOLDER, settings=settings or {}), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="workshop")
        self.home, self.profile = wiring.home, wiring.profile
        return wiring.result

    # The Wiring Run //

    def test_a_wiring_run_hands_the_hooks_and_writes_the_watcher_settings_with_no_issue(self) -> None:
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), [])
        wired = result.wired_folder
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        for event in HOOK_EVENTS:
            [handler] = watcher_handlers(settings, event)
            self.assertIs(handler["asyncRewake"], True)
            self.assertEqual(shlex.split(handler["command"])[-3:], [str(WATCHER_FILE), str(wired), MODULE_NAME])
            self.assertGreater(handler["timeout"], DEFAULTS["give_up_seconds"])
        values = hang_settings.read_hang_settings(wired, MODULE_NAME)
        self.assertEqual({key: values[key] for key in DEFAULTS}, DEFAULTS)
        self.assertEqual(values["state_folder"], str(self.profile / LOCAL_FOLDER_NAME / STATE_FOLDER_NAME))
        self.assertTrue(Path(values["transcript_reader"]).is_file())

    def test_an_option_of_the_wrong_form_is_an_issue_and_wires_no_hang_check(self) -> None:
        result = self.wire({"repeat_seconds": "often"})
        messages = [issue["message"] for issue in result.issues.as_dicts()]
        self.assertEqual(len(messages), 1)
        self.assertIn("repeat_seconds", messages[0])
        self.assertFalse((result.wired_folder / SETTINGS_FILE_NAME).exists())
        self.assertIsNone(hang_settings.read_hang_settings(result.wired_folder, MODULE_NAME))

    # The Watcher As Claude Runs It //

    def test_the_hook_wakes_the_session_when_a_subagent_hangs_in_a_call_through_the_wake_adapter(self) -> None:
        wired = self.wire(QUICK_WAITS).wired_folder
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        [handler] = watcher_handlers(settings, "SubagentStart")
        transcript = self.root / "projects" / "work" / f"{SESSION_ID}.jsonl"
        worker = transcript.with_suffix("") / "subagents" / "agent-a1.jsonl"
        worker.parent.mkdir(parents=True)
        shutil.copy(FIXTURES / "session.jsonl", transcript)
        shutil.copy(FIXTURES / "worker-in-a-call.jsonl", worker)
        event = {"hook_event_name": "SubagentStart", "session_id": SESSION_ID, "transcript_path": str(transcript), "agent_id": "a1"}
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1", WIRED_FOLDER_VARIABLE: str(wired)}
        done = subprocess.run(["bash", "-c", handler["command"]], input=json.dumps(event), capture_output=True, text=True, env=environment, cwd=str(self.root), timeout=TIMEOUT_SECONDS)
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn("worker a1", done.stderr)
        self.assertIn("a call of Bash", done.stderr)

    # The Hooks' Input //

    def test_the_hooks_input_becomes_the_neutral_event(self) -> None:
        watcher = watcher_file()
        base = {"session_id": SESSION_ID, "transcript_path": "/t.jsonl"}
        started = watcher.session_event({**base, "hook_event_name": "SubagentStart", "agent_id": "a1"})
        self.assertEqual((started.worker_started, started.worker_stopped, started.running_commands), ("a1", "", None))
        stopped = watcher.session_event({**base, "hook_event_name": "SubagentStop", "agent_id": "a1", "background_tasks": [{"id": "t1", "status": "running"}, {"id": "t2", "status": "done"}, "bad"]})
        self.assertEqual((stopped.worker_started, stopped.worker_stopped, stopped.running_commands), ("", "a1", ["t1"]))
        self.assertTrue(watcher.session_event({**base, "hook_event_name": "SessionStart", "source": "resume"}).new_process)
        self.assertFalse(watcher.session_event({**base, "hook_event_name": "SessionStart", "source": "compact"}).new_process)


if __name__ == "__main__":
    unittest.main()
