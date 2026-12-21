"""Tests of loading on demand for Claude: a wiring run of a temporary profile that loads this module, a fixture module that hands pieces loaded on demand, and the brand's agent module, on a temporary engine root and a temporary home; the written hooks run as Claude runs them, through the entry script; and the edge cases of the hook scripts."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, wire_temporary_profile, write_text
from baseline.connectors.wire_profile import WireProfileResult
from baseline.connectors.wiring_load import PHASE_HAND, load_wiring
from baseline.file_names import LOCAL_FOLDER_NAME
from baseline.issues.issues import Issues

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
MODULE_NAME = MODULE_FOLDER.name
BRAND = WIRING_FOLDER.name
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude" / "seed-notes"
DEFAULTS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]
SETTINGS_FILE_NAME = "settings.json"
SESSION_ID = "session-1"
TIMEOUT_SECONDS = 30

# The settings of this module that turn every part of loading on demand on.
ALL_ON = {"file_pointers": True, "guard": True, "loaded_log": True, "prompt_line": True}

# HELPERS ---------------------------------------------------------------- #


def wiring_file(name: str):
    """Import one file of this wiring by its path, with its folder and the module's neutral scripts on the path, writing no bytecode into the module's folder."""
    if str(WIRING_FOLDER) not in sys.path:
        sys.path.insert(0, str(WIRING_FOLDER))
    spec = importlib.util.spec_from_file_location(f"content_on_demand_{name}", WIRING_FOLDER / f"{name}.py")
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


def connector_file(function_name: str):
    """Import the file of one of this module's hand connectors as the wiring loads it, so that its relative imports resolve."""
    wirings = load_wiring([SimpleNamespace(name=MODULE_NAME, folder=str(MODULE_FOLDER))], BRAND, Issues())
    [function] = [connector.function for connector in wirings[0].connectors[PHASE_HAND] if connector.function.__name__ == function_name]
    return importlib.import_module(function.__module__)


def files_holding(folder: Path, text: str) -> List[str]:
    """List the files under a folder whose text holds the given text."""
    return [path for path in files_under(folder) if text in (folder / path).read_text(encoding="utf-8")]


# VARIABLES ---------------------------------------------------------------- #

GUARD = wiring_file("guard")
LOADED_LOG_HOOK = wiring_file("loaded_log_hook")
SESSION_START = wiring_file("session_start")
LOADING_HOOKS = connector_file("hand_loading_hooks")

# CORE - TESTS ---------------------------------------------------------------- #


class LoadingWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, settings: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        modules = [LoadedModule(MODULE_FOLDER, settings=settings or {}), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="seeds")
        self.home, self.engine, self.profile = wiring.home, wiring.engine, wiring.profile
        return wiring.result

    def state_folder(self) -> Path:
        """Give the profile's state folder, where each session has its folder."""
        return self.profile / LOCAL_FOLDER_NAME / "state"

    # The Wiring Run //

    def test_a_wiring_run_hands_the_hooks_the_pointers_and_the_files_with_only_the_listed_issues(self) -> None:
        result = self.wire(ALL_ON)
        self.assertEqual(result.issues.as_dicts(), [])
        wired = result.wired_folder
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        expected = LOADING_HOOKS.loading_hooks({**DEFAULTS, **ALL_ON}, str(self.engine), MODULE_NAME, str(self.state_folder()), str(wired))
        for event, entries in expected.items():
            self.assertIn(entries[0], settings["hooks"][event])
        pointer = DEFAULTS["pointer_line"].replace("{name}", "cataloguing")
        self.assertEqual([path for path in files_holding(wired, pointer) if "catalogue/**/*.csv" in (wired / path).read_text(encoding="utf-8")], ["rules/cataloguing.md"])
        self.assertEqual(files_holding(wired, DEFAULTS["pointer_line"].replace("{name}", "swap-days")), [])
        pieces = json.loads((wired / MODULE_NAME / "pieces.json").read_text(encoding="utf-8"))
        self.assertEqual(pieces, {"pieces": {"cataloguing": ["catalogue/**/*.csv"]}})
        self.assertEqual((wired / MODULE_NAME / "prompt-line.txt").read_text(encoding="utf-8"), DEFAULTS["prompt_line_text"] + "\n")

    def test_options_turn_the_pointers_and_the_hooks_off_and_an_option_of_the_wrong_form_is_an_issue(self) -> None:
        result = self.wire({"file_pointers": False, "guard": True, "prompt_line": False, "loaded_log": False, "loaded_log_keep_days": 0})
        found = [issue["message"] for issue in result.issues.as_dicts()]
        self.assertEqual(len(found), 2)
        self.assertTrue(any("loaded_log_keep_days" in message for message in found))
        self.assertTrue(any("guard is off" in message for message in found))
        wired = result.wired_folder
        self.assertFalse((wired / "rules").exists())
        self.assertFalse((wired / MODULE_NAME).exists())
        self.assertEqual(files_holding(wired, f"{MODULE_NAME} "), [])

    # The Hooks As Claude Runs Them //

    def run_hook(self, settings: dict, event: str, event_input: dict, project: Path) -> subprocess.CompletedProcess:
        """Run the command of this module's hook of an event as Claude runs it, in a session with no session variable, with the event's JSON on standard input."""
        [command] = [hook["command"] for entry in settings["hooks"][event] for hook in entry["hooks"] if MODULE_NAME in hook["command"]]
        environment = {
            "HOME": str(self.home),
            "PATH": os.environ.get("PATH", ""),
            "PYTHONDONTWRITEBYTECODE": "1",
            "CLAUDE_PROJECT_DIR": str(project),
        }
        return subprocess.run(["bash", "-c", command], input=json.dumps(event_input), capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)

    def test_the_guard_blocks_a_write_until_the_loaded_log_lists_its_piece_and_the_prompt_line_and_the_clearing_run(self) -> None:
        result = self.wire(ALL_ON)
        settings = json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        project = self.root / "seed-bank"
        write_event = {"session_id": SESSION_ID, "cwd": str(project), "tool_name": "Write", "tool_input": {"file_path": str(project / "catalogue" / "beans.csv"), "content": "x"}}
        blocked = self.run_hook(settings, "PreToolUse", write_event, project)
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("catalogue/beans.csv is governed by cataloguing", blocked.stderr)
        loaded = self.run_hook(settings, "PostToolUse", {"session_id": SESSION_ID, "tool_name": "Skill", "tool_input": {"skill": "cataloguing"}}, project)
        self.assertEqual((loaded.returncode, loaded.stdout, loaded.stderr), (0, "", ""))
        log = self.state_folder() / SESSION_ID / "loaded-log.json"
        self.assertEqual(json.loads(log.read_text(encoding="utf-8")), {"loaded": ["cataloguing"]})
        passed = self.run_hook(settings, "PreToolUse", write_event, project)
        self.assertEqual((passed.returncode, passed.stderr), (0, ""))
        prompt = self.run_hook(settings, "UserPromptSubmit", {"session_id": SESSION_ID, "prompt": "hello"}, project)
        self.assertEqual((prompt.returncode, prompt.stdout), (0, DEFAULTS["prompt_line_text"] + "\n"))
        cleared = self.run_hook(settings, "SessionStart", {"session_id": SESSION_ID, "source": "clear"}, project)
        self.assertEqual(cleared.returncode, 0)
        self.assertFalse(log.exists())


class HookScriptsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.state = self.root / "state"
        self.pieces = self.root / "pieces.json"
        write_text(self.pieces, json.dumps({"pieces": {"cataloguing": ["catalogue/**/*.csv"]}}))

    def guard(self, event: dict, environ: Optional[Dict[str, str]] = None) -> int:
        """Run the guard's main on an event."""
        return GUARD.main([str(self.state), str(self.pieces)], environ or {}, json.dumps(event))

    def test_the_guard_reads_a_notebook_write_and_takes_the_working_folder_when_no_project_folder_is_set(self) -> None:
        event = {"session_id": SESSION_ID, "cwd": "/work", "tool_input": {"notebook_path": "/work/catalogue/beans.csv"}}
        self.assertEqual(self.guard(event), 2)

    def test_the_guard_lets_a_workers_call_a_call_without_a_file_and_a_bad_input_pass(self) -> None:
        governed = {"session_id": SESSION_ID, "cwd": "/work", "tool_input": {"file_path": "/work/catalogue/beans.csv"}}
        for event in ({**governed, "agent_id": "worker-7"}, {**governed, "tool_input": {}}, {**governed, "session_id": "../x"}, {}):
            with self.subTest(event=event):
                self.assertEqual(self.guard(event), 0)
        self.assertEqual(GUARD.main([str(self.state), str(self.pieces)], {}, "not json"), 0)
        self.assertEqual(GUARD.main([str(self.state)], {}, json.dumps(governed)), 0)

    def test_a_session_start_empties_the_loaded_log_for_a_clear_and_a_compaction_and_keeps_it_for_a_resume_and_a_startup(self) -> None:
        for source, emptied in (("clear", True), ("compact", True), ("resume", False), ("startup", False)):
            with self.subTest(source=source):
                log = self.state / SESSION_ID / "loaded-log.json"
                write_text(log, json.dumps({"loaded": ["cataloguing"]}))
                self.assertEqual(SESSION_START.main([str(self.state), "7"], json.dumps({"session_id": SESSION_ID, "source": source})), 0)
                self.assertEqual(log.exists(), not emptied)

    def test_the_loaded_log_records_a_command_by_its_name_and_leaves_a_workers_call_out(self) -> None:
        LOADED_LOG_HOOK.main([str(self.state)], json.dumps({"session_id": SESSION_ID, "command_name": "plugin:label-print"}))
        LOADED_LOG_HOOK.main([str(self.state)], json.dumps({"session_id": SESSION_ID, "agent_id": "worker-7", "tool_input": {"skill": "cataloguing"}}))
        log = json.loads((self.state / SESSION_ID / "loaded-log.json").read_text(encoding="utf-8"))
        self.assertEqual(log, {"loaded": ["plugin:label-print"]})


if __name__ == "__main__":
    unittest.main()
