"""Tests of the wrap's wiring for Claude: a wiring run of a temporary profile that loads this module and the brand's agent module, on a temporary engine root and a temporary home; the watcher of the idle wrap run through the wake adapter as Claude runs the hook; and the module's scripts run through the entry script."""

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

from baseline.features.modules.module_code import import_module_file
from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, wire_temporary_profile
from baseline.features.wired_folder.places import find_module_file
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.file_names import LOCAL_FOLDER_NAME, SESSIONS_FOLDER_NAME
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.names.names import path_key
from lib.options.settings_file import SESSIONS_FOLDER_KEY
from lib.runs.runs import run_line
from lib.sessions.folders import find_session_folder, make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE
from lib.sessions.watchers import read_watcher_settings

MODULE_FOLDER = Path(__file__).resolve().parents[5]
WIRING_FOLDER = MODULE_FOLDER / "features" / "idle_wrap" / "wiring" / "claude"
IDLE_WRAP_FOLDER = MODULE_FOLDER / "features" / "idle_wrap"

idle_wrap = import_module_file(IDLE_WRAP_FOLDER / "idle_wrap.py")
idle_wrap_settings = import_module_file(IDLE_WRAP_FOLDER / "idle_wrap_settings.py")

# CONSTANTS ---------------------------------------------------------------- #

MODULE_NAME = path_key(MODULE_FOLDER)
BRAND = WIRING_FOLDER.name
SKILL_HANDLER = MODULE_FOLDER / "__fixtures__" / "content" / "skill-handler"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "idle_wrap" / "wiring" / "claude"
WATCHER_FILE = WIRING_FOLDER / "idle_wrap_watcher.py"
DEFAULTS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]["idle_wrap"]
SETTINGS_FILE_NAME = "settings.json"
INSTRUCTION_FILE = "CLAUDE.md"
PROMPT_EVENT = "UserPromptSubmit"
SESSION_ID = "session-1"
TIMEOUT_SECONDS = 30
# Waits short enough that a watcher run as Claude runs it wakes the session within a second.
QUICK_WAITS = {"idle_wrap": {"give_up_seconds": 5, "idle_seconds": 0.3}}

# HELPERS ---------------------------------------------------------------- #


def watcher_handlers(settings: dict) -> List[dict]:
    """List the handlers of the hook at each prompt that run this module's watcher."""
    entries = settings.get("hooks", {}).get(PROMPT_EVENT, [])
    return [hook for entry in entries for hook in entry["hooks"] if str(WATCHER_FILE) in hook["command"]]


# CORE - TESTS ---------------------------------------------------------------- #


class SessionWrapWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, settings: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        modules = [LoadedModule(MODULE_FOLDER, options=settings or {}), LoadedModule(SKILL_HANDLER), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(self.root, BRAND, modules)
        self.home, self.engine = wiring.home, wiring.engine
        self.sessions = wiring.profile / LOCAL_FOLDER_NAME / SESSIONS_FOLDER_NAME
        return wiring.result

    def environment(self, wired: Path) -> dict:
        """Give the environment of a command that Claude runs in a session of the wired folder."""
        return {
            "HOME": str(self.home),
            "PATH": os.environ.get("PATH", ""),
            "PYTHONDONTWRITEBYTECODE": "1",
            WIRED_FOLDER_VARIABLE: str(wired),
            SESSION_ID_VARIABLE: SESSION_ID,
        }

    def run_command(self, command: str, wired: Path, input_text: str = "") -> subprocess.CompletedProcess:
        """Run a shell command as Claude runs it in a session of the wired folder, in a working folder of the test."""
        work = self.root / "work"
        work.mkdir(exist_ok=True)
        return subprocess.run(["bash", "-c", command], input=input_text, capture_output=True, text=True, env=self.environment(wired), cwd=str(work), timeout=TIMEOUT_SECONDS)

    # The Wiring Run //

    def test_a_wiring_run_hands_the_hook_and_writes_the_watcher_settings_and_the_skills_with_no_issue(self) -> None:
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), [])
        wired = result.wired_folder
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        [handler] = watcher_handlers(settings)
        self.assertIs(handler["asyncRewake"], True)
        self.assertEqual(shlex.split(handler["command"])[-3:], [str(WATCHER_FILE), str(wired), MODULE_NAME])
        self.assertGreater(handler["timeout"], DEFAULTS["give_up_seconds"])
        values = read_watcher_settings(find_module_file(wired, MODULE_NAME, idle_wrap_settings.SETTINGS_FILE_NAME), idle_wrap_settings.OPTION_CHECKS)
        self.assertEqual({key: values[key] for key in idle_wrap_settings.OPTION_CHECKS}, {key: DEFAULTS[key] for key in idle_wrap_settings.OPTION_CHECKS})
        self.assertEqual(values[SESSIONS_FOLDER_KEY], str(self.sessions))
        self.assertTrue(Path(values["transcript_reader"]).is_file())
        written = files_under(wired)
        for skill in idle_wrap.WRAP_SKILLS:
            self.assertTrue(any(f"/{skill}" in f"/{path}" for path in written), skill)

    def test_the_always_on_text_names_the_folder_for_temporary_files_of_the_profile(self) -> None:
        wired = self.wire().wired_folder
        text = (wired / INSTRUCTION_FILE).read_text(encoding="utf-8")
        self.assertIn(f"`{(self.sessions.parent / '~tmp').as_posix()}`", text)

    def test_an_option_of_the_wrong_form_takes_its_default_with_one_issue_and_the_idle_wrap_is_wired(self) -> None:
        result = self.wire({"idle_wrap": {"idle_seconds": 0}})
        messages = [issue["message"] for issue in result.issues.as_dicts()]
        self.assertEqual(len(messages), 1)
        self.assertIn("idle_wrap.idle_seconds", messages[0])
        self.assertIn("so its default applies", messages[0])
        self.assertTrue((result.wired_folder / SETTINGS_FILE_NAME).exists())
        self.assertIsNotNone(read_watcher_settings(find_module_file(result.wired_folder, MODULE_NAME, idle_wrap_settings.SETTINGS_FILE_NAME), idle_wrap_settings.OPTION_CHECKS))

    def test_a_feature_that_is_off_leaves_out_its_skill_and_its_hook(self) -> None:
        result = self.wire({"features": {"idle_wrap": False}})
        self.assertEqual(result.issues.as_dicts(), [])
        written = files_under(result.wired_folder)
        self.assertFalse(any(f"/{idle_wrap.IDLE_WRAP_SKILL}/" in f"/{path}" for path in written))
        self.assertEqual(watcher_handlers(json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))), [])

    # The Watcher As Claude Runs It //

    def test_the_hook_wakes_an_idle_session_that_wrote_a_file_through_the_wake_adapter(self) -> None:
        result = self.wire(QUICK_WAITS)
        wired = result.wired_folder
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        [handler] = watcher_handlers(settings)
        transcript = self.root / "transcripts" / f"{SESSION_ID}.jsonl"
        transcript.parent.mkdir(parents=True)
        shutil.copy(FIXTURES / "wrote-a-file.jsonl", transcript)
        event = {"hook_event_name": PROMPT_EVENT, "session_id": SESSION_ID, "transcript_path": str(transcript), "prompt": "go on"}
        done = self.run_command(handler["command"], wired, json.dumps(event))
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn(f"`{idle_wrap.IDLE_WRAP_SKILL}`", done.stderr)
        self.assertEqual(done.stdout, "")

    # The Scripts Through The Entry Script //

    def test_the_notes_and_the_state_of_the_session_run_through_the_entry_script(self) -> None:
        wired = self.wire().wired_folder
        make_session_folder(self.sessions, SESSION_ID)
        appended = self.run_command(run_line(str(self.engine), wired, MODULE_FOLDER, "content/skills/idle-wrap/scripts/notes.py", ["append", "decided the layout"]), wired)
        self.assertEqual(appended.returncode, 0, appended.stderr)
        self.assertIn("decided the layout", (find_session_folder(self.sessions, SESSION_ID) / "notes.md").read_text(encoding="utf-8"))
        state = self.run_command(run_line(str(self.engine), wired, MODULE_FOLDER, "content/skills/wrap/scripts/wrap_state.py"), wired)
        self.assertEqual(state.returncode, 0, state.stderr)
        self.assertIn(f"Session: {SESSION_ID}", state.stdout)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
