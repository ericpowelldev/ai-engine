"""Tests of loading on demand for Claude: a wiring run of a temporary profile that loads this module, a fixture module that hands skills, and the brand's agent module, on a temporary engine root and a temporary home; the written hooks run as Claude runs them, through the entry script; and the edge cases of the hook scripts."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, wire_temporary_profile, wiring_file, write_text
from baseline.features.wired_folder.places import read_places
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.file_names import LOCAL_FOLDER_NAME, SESSIONS_FOLDER_NAME, WIRING_LOG_PATH
from lib.names.names import path_key
from lib.sessions.folders import find_session_folder, make_session_folder

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
WIRING_FOLDER = MODULE_FOLDER / "features" / "on_demand" / "wiring" / "claude"
MODULE_NAME = path_key(MODULE_FOLDER)
BRAND = WIRING_FOLDER.name
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "on_demand" / "wiring" / "claude" / "seed-notes"
DEFAULTS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]["on_demand"]
SETTINGS_FILE_NAME = "settings.json"
SESSION_ID = "session-1"
# The settings that leave off the features of the module that write no part of loading on demand.
LOADING_ONLY = {"features": {"budgets": False, "lookup": False}}
TIMEOUT_SECONDS = 30

# The settings of this module that turn every part of loading on demand on.
ALL_ON = {"file_pointers": True, "guard": True, "loaded_log": True, "prompt_line": True}

# VARIABLES ---------------------------------------------------------------- #

GUARD = wiring_file(MODULE_FOLDER, "on_demand", BRAND, "guard")
LOADED_LOG_HOOK = wiring_file(MODULE_FOLDER, "on_demand", BRAND, "loaded_log_hook")
SESSION_START = wiring_file(MODULE_FOLDER, "on_demand", BRAND, "session_start")
LOADING_HOOKS = wiring_file(MODULE_FOLDER, "on_demand", BRAND, "loading_hooks")

# HELPERS ---------------------------------------------------------------- #


def files_holding(folder: Path, text: str) -> List[str]:
    """List the files under a wired folder whose text holds the given text, leaving out the wiring's log, which names each module's folder in its issues."""
    return [path for path in files_under(folder) if path != WIRING_LOG_PATH and text in (folder / path).read_text(encoding="utf-8")]


# CORE - TESTS ---------------------------------------------------------------- #


class LoadingWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, settings: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        modules = [LoadedModule(MODULE_FOLDER, options={**LOADING_ONLY, **({"on_demand": settings} if settings else {})}), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="seeds")
        self.home, self.engine, self.profile = wiring.home, wiring.engine, wiring.profile
        return wiring.result

    def sessions_folder(self) -> Path:
        """Give the profile's sessions folder, where each session has its folder."""
        return self.profile / LOCAL_FOLDER_NAME / SESSIONS_FOLDER_NAME

    # The Wiring Run //

    def test_a_wiring_run_hands_the_hooks_the_pointers_and_the_files_with_only_the_listed_issues(self) -> None:
        result = self.wire(ALL_ON)
        self.assertEqual(result.issues.as_dicts(), [])
        wired = result.wired_folder
        wired_module = read_places(wired).wired_module_folder(MODULE_NAME)
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        expected = LOADING_HOOKS.loading_hooks({**DEFAULTS, **ALL_ON}, str(self.engine), wired_module, str(MODULE_FOLDER), str(self.sessions_folder()), str(wired))
        for event, entries in expected.items():
            self.assertIn(entries[0], settings["hooks"][event])
        pointer = DEFAULTS["pointer_line"].replace("{name}", "cataloguing")
        self.assertEqual([path for path in files_holding(wired, pointer) if "catalogue/**/*.csv" in (wired / path).read_text(encoding="utf-8")], ["rules/cataloguing.md"])
        self.assertEqual(files_holding(wired, DEFAULTS["pointer_line"].replace("{name}", "swap-days")), [])
        guarded = json.loads((wired / wired_module / "guarded.json").read_text(encoding="utf-8"))
        self.assertEqual(guarded, {"patterns": {"cataloguing": ["catalogue/**/*.csv"]}})
        self.assertEqual((wired / wired_module / "prompt-line.txt").read_text(encoding="utf-8"), DEFAULTS["prompt_line_text"] + "\n")

    def test_options_turn_the_pointers_and_the_hooks_off_and_an_option_of_the_wrong_form_is_an_issue(self) -> None:
        result = self.wire({"file_pointers": False, "guard": True, "prompt_line": False, "loaded_log": False, "loaded_log_keep_days": 0})
        found = [issue["message"] for issue in result.issues.as_dicts()]
        self.assertEqual(len(found), 2)
        self.assertTrue(any("on_demand.loaded_log_keep_days" in message for message in found))
        self.assertTrue(any("guard is off" in message for message in found))
        wired = result.wired_folder
        self.assertFalse((wired / "rules").exists())
        self.assertFalse((wired / read_places(wired).wired_module_folder(MODULE_NAME)).exists())
        events = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8")).get("hooks", {})
        self.assertNotIn(f"{shlex.quote(str(MODULE_FOLDER))} ", json.dumps(events))

    def test_a_text_of_only_spaces_is_refused_and_the_default_applies(self) -> None:
        result = self.wire({"pointer_line": " "})
        [issue] = result.issues.as_dicts()
        self.assertIn("on_demand.pointer_line", issue["message"])
        self.assertTrue(files_holding(result.wired_folder, DEFAULTS["pointer_line"].replace("{name}", "cataloguing")))

    # The Hooks As Claude Runs Them //

    def run_hook(self, settings: dict, event: str, event_input: dict, project: Path) -> subprocess.CompletedProcess:
        """Run the command of this module's hook of an event as Claude runs it, in a session with no session variable, with the event's JSON on standard input."""
        [command] = [hook["command"] for entry in settings["hooks"][event] for hook in entry["hooks"] if str(MODULE_FOLDER) in hook["command"]]
        environment = {
            "HOME": str(self.home),
            "PATH": os.environ.get("PATH", ""),
            "PYTHONDONTWRITEBYTECODE": "1",
            "CLAUDE_PROJECT_DIR": str(project),
        }
        return subprocess.run(["bash", "-c", command], input=json.dumps(event_input), capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)

    def test_the_guard_blocks_a_write_until_the_loaded_log_lists_its_skill_and_the_prompt_line_and_the_clearing_run(self) -> None:
        result = self.wire(ALL_ON)
        settings = json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        project = self.root / "seed-bank"
        write_event = {"session_id": SESSION_ID, "cwd": str(project), "tool_name": "Write", "tool_input": {"file_path": str(project / "catalogue" / "beans.csv"), "content": "x"}}
        blocked = self.run_hook(settings, "PreToolUse", write_event, project)
        self.assertEqual((blocked.returncode, blocked.stderr), (0, ""))
        answer = json.loads(blocked.stdout)["hookSpecificOutput"]
        self.assertEqual((answer["hookEventName"], answer["permissionDecision"]), ("PreToolUse", "deny"))
        self.assertIn("catalogue/beans.csv is governed by cataloguing", answer["permissionDecisionReason"])
        loaded = self.run_hook(settings, "PostToolUse", {"session_id": SESSION_ID, "tool_name": "Skill", "tool_input": {"skill": "cataloguing"}}, project)
        self.assertEqual((loaded.returncode, loaded.stdout, loaded.stderr), (0, "", ""))
        log = find_session_folder(self.sessions_folder(), SESSION_ID) / "loaded-log.json"
        self.assertEqual(json.loads(log.read_text(encoding="utf-8")), {"loaded": ["cataloguing"]})
        passed = self.run_hook(settings, "PreToolUse", write_event, project)
        self.assertEqual((passed.returncode, passed.stdout, passed.stderr), (0, "", ""))
        prompt = self.run_hook(settings, "UserPromptSubmit", {"session_id": SESSION_ID, "prompt": "hello"}, project)
        self.assertEqual((prompt.returncode, prompt.stdout), (0, DEFAULTS["prompt_line_text"] + "\n"))
        cleared = self.run_hook(settings, "SessionStart", {"session_id": SESSION_ID, "source": "clear"}, project)
        self.assertEqual(cleared.returncode, 0)
        self.assertFalse(log.exists())

    def test_no_hook_stops_its_event_when_the_engine_is_gone(self) -> None:
        settings = json.loads((self.wire(ALL_ON).wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        self.engine.rename(self.root / "moved-engine")
        for event in LOADING_HOOKS.loading_hooks({**DEFAULTS, **ALL_ON}, "", "", "", "", ""):
            with self.subTest(event=event):
                done = self.run_hook(settings, event, {"session_id": SESSION_ID}, self.root)
                self.assertEqual((done.returncode, done.stdout), (0, ""))
                self.assertEqual(done.stderr, "")


class HookScriptsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.sessions = self.root / "sessions"
        self.guarded = self.root / "guarded.json"
        write_text(self.guarded, json.dumps({"patterns": {"cataloguing": ["catalogue/**/*.csv"]}}))

    def guard(self, event_text: str, arguments: Optional[List[str]] = None) -> str:
        """Run the guard's main on an event's text, check that it gives 0, and give what it prints."""
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.assertEqual(GUARD.main([str(self.sessions), str(self.guarded)] if arguments is None else arguments, {}, event_text), 0)
        return printed.getvalue()

    def test_the_guard_reads_a_notebook_write_and_takes_the_working_folder_when_no_project_folder_is_set(self) -> None:
        event = {"session_id": SESSION_ID, "cwd": "/work", "tool_input": {"notebook_path": "/work/catalogue/beans.csv"}}
        self.assertEqual(json.loads(self.guard(json.dumps(event)))["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertFalse(self.sessions.exists())

    def test_the_guard_lets_a_workers_call_a_call_without_a_file_and_a_bad_input_pass(self) -> None:
        governed = {"session_id": SESSION_ID, "cwd": "/work", "tool_input": {"file_path": "/work/catalogue/beans.csv"}}
        for event in ({**governed, "agent_id": "worker-7"}, {**governed, "tool_input": {}}, {**governed, "session_id": "../x"}, {}):
            with self.subTest(event=event):
                self.assertEqual(self.guard(json.dumps(event)), "")
        self.assertEqual(self.guard("not json"), "")
        self.assertEqual(self.guard(json.dumps(governed), [str(self.sessions)]), "")

    def test_a_session_start_empties_the_loaded_log_for_a_clear_and_a_compaction_and_keeps_it_for_a_resume_and_a_startup(self) -> None:
        for source, emptied in (("clear", True), ("compact", True), ("resume", False), ("startup", False)):
            with self.subTest(source=source):
                log = make_session_folder(self.sessions, SESSION_ID) / "loaded-log.json"
                write_text(log, json.dumps({"loaded": ["cataloguing"]}))
                self.assertEqual(SESSION_START.main([str(self.sessions), "7"], json.dumps({"session_id": SESSION_ID, "source": source})), 0)
                self.assertEqual(log.exists(), not emptied)

    def test_the_loaded_log_records_a_command_by_its_name_and_leaves_a_workers_call_out(self) -> None:
        LOADED_LOG_HOOK.main([str(self.sessions)], json.dumps({"session_id": SESSION_ID, "command_name": "plugin:label-print"}))
        LOADED_LOG_HOOK.main([str(self.sessions)], json.dumps({"session_id": SESSION_ID, "agent_id": "worker-7", "tool_input": {"skill": "cataloguing"}}))
        log = json.loads((find_session_folder(self.sessions, SESSION_ID) / "loaded-log.json").read_text(encoding="utf-8"))
        self.assertEqual(log, {"loaded": ["plugin:label-print"]})


if __name__ == "__main__":
    unittest.main()
