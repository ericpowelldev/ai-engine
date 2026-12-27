"""Tests of the hang check's wiring for Claude: a wiring run of a temporary profile that loads this module and the brand's agent module, on a temporary engine root and a temporary home; the watcher run through the wake adapter as Claude runs the hook; and the reading of the hooks' input."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile, wiring_file
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import find_module_file
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.file_names import LOCAL_FOLDER_NAME, SESSIONS_FOLDER_NAME
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.names.names import path_key
from lib.options.settings_file import SESSIONS_FOLDER_KEY
from lib.sessions.watchers import read_watcher_settings

MODULE_FOLDER = Path(__file__).resolve().parents[5]
HANG_FOLDER = MODULE_FOLDER / "features" / "hang_check"
WIRING_FOLDER = HANG_FOLDER / "wiring" / "claude"

hang_settings = import_module_file(HANG_FOLDER / "hang_settings.py")

# CONSTANTS ---------------------------------------------------------------- #

MODULE_NAME = path_key(MODULE_FOLDER)
BRAND = WIRING_FOLDER.name
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "hang_check" / "wiring" / "claude"
WATCHER_FILE = WIRING_FOLDER / "hang_watcher.py"
MODULE_OPTIONS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]["hang_check"]
DEFAULTS = {name: MODULE_OPTIONS[name] for name in ("give_up_seconds", "hang_seconds", "repeat_seconds")}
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


# CORE - TESTS ---------------------------------------------------------------- #


class HangCheckWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, settings: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        modules = [LoadedModule(MODULE_FOLDER, options={"hang_check": settings} if settings else {}), LoadedModule(agent_module_folder(BRAND))]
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
        values = read_watcher_settings(find_module_file(wired, MODULE_NAME, hang_settings.SETTINGS_FILE_NAME), hang_settings.OPTION_CHECKS)
        self.assertEqual({key: values[key] for key in DEFAULTS}, DEFAULTS)
        self.assertEqual(values[SESSIONS_FOLDER_KEY], str(self.profile / LOCAL_FOLDER_NAME / SESSIONS_FOLDER_NAME))
        self.assertTrue(Path(values["transcript_reader"]).is_file())

    def test_an_option_of_the_wrong_form_takes_its_default_with_one_issue_and_the_hang_check_is_wired(self) -> None:
        result = self.wire({"repeat_seconds": "often"})
        messages = [issue["message"] for issue in result.issues.as_dicts()]
        self.assertEqual(len(messages), 1)
        self.assertIn("repeat_seconds", messages[0])
        self.assertIn("so its default applies", messages[0])
        self.assertTrue((result.wired_folder / SETTINGS_FILE_NAME).exists())
        self.assertIsNotNone(read_watcher_settings(find_module_file(result.wired_folder, MODULE_NAME, hang_settings.SETTINGS_FILE_NAME), hang_settings.OPTION_CHECKS))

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
        watcher = wiring_file(MODULE_FOLDER, "hang_check", BRAND, "hang_watcher")
        base = {"session_id": SESSION_ID, "transcript_path": "/t.jsonl"}
        started = watcher.session_event({**base, "hook_event_name": "SubagentStart", "agent_id": "a1"})
        self.assertEqual((started.worker_started, started.worker_stopped, started.running_tasks), ("a1", "", None))
        stopped = watcher.session_event({**base, "hook_event_name": "SubagentStop", "agent_id": "a1", "background_tasks": [{"id": "t1", "status": "running", "command": "npm test"}, {"id": "t2", "status": "done"}, "bad"]})
        self.assertEqual((stopped.worker_started, stopped.worker_stopped, stopped.running_tasks), ("", "a1", {"t1": "npm test"}))
        self.assertTrue(watcher.session_event({**base, "hook_event_name": "SessionStart", "source": "resume"}).new_process)
        self.assertFalse(watcher.session_event({**base, "hook_event_name": "SessionStart", "source": "compact"}).new_process)

    def test_every_running_task_but_a_subagent_counts(self) -> None:
        watcher = wiring_file(MODULE_FOLDER, "hang_check", BRAND, "hang_watcher")
        kinds = ("shell", "monitor", "workflow", "teammate", "cloud session", "MCP task", "a kind of its own")
        tasks = [{"id": kind, "type": kind, "status": "running"} for kind in kinds]
        tasks += [{"id": "untyped", "status": "running"}, {"id": "a1", "type": "subagent", "status": "running"}]
        self.assertEqual(list(watcher.running_tasks({"background_tasks": tasks})), [*kinds, "untyped"])

    def test_a_running_task_with_no_command_of_text_has_an_empty_one(self) -> None:
        watcher = wiring_file(MODULE_FOLDER, "hang_check", BRAND, "hang_watcher")
        tasks = [{"id": "t1", "status": "running"}, {"id": "t2", "status": "running", "command": 5}]
        self.assertEqual(watcher.running_tasks({"background_tasks": tasks}), {"t1": "", "t2": ""})


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
