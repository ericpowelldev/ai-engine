"""Tests of the start of a Claude session: a wiring run of a temporary profile that loads a fixture module handing parts, this module, and the brand's agent module, on a temporary engine root and a temporary home, then the handed hook run as the agent runs it, through the entry script of that engine root, with a sample of the event's input."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import json
import os
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, wire_temporary_profile, write_text
from baseline.file_names import WIRING_LOG_FILE_NAME
from baseline.launching.path_entry import machine_platform
from baseline.launching.variables import LAUNCHED_WIRED_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, orientation_report_part_problem
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
MODULE_NAME = path_key(MODULE_FOLDER)
FIXTURE_NAME = "report-notes"
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / FIXTURE_NAME
SETTINGS_FILE_NAME = "settings.json"
README_NAME = "README.md"
SESSION_ID = "session-1"
TIMEOUT_SECONDS = 60
MARKER_ISSUE = {"source": "marker", "message": "read from the log"}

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


def issue_line(issue: Dict[str, str]) -> str:
    """Give the line of an issue in the report."""
    return f"- {issue['source']}: {issue['message']}"


# VARIABLES ---------------------------------------------------------------- #

SESSION_START = load_file(WIRING_FOLDER / "session_start.py", "session_orientation_session_start")
SESSION_START_HOOK = load_file(WIRING_FOLDER / "session_start_hook.py", "session_orientation_session_start_hook")
FIXTURE_CONNECTORS = load_file(FIXTURE_MODULE / "wiring" / "shared" / "connectors.py", "report_notes_connectors")

# The issues of the wiring: the value of the fixture module that is no part.
EXPECTED_ISSUES = [
    {
        "source": f"module {MODULE_NAME}",
        "message": f"the handoff {ORIENTATION_REPORT_PART}: {orientation_report_part_problem(FIXTURE_CONNECTORS.NOT_A_PART)}, so it is left out",
    }
]

# CORE - TESTS ---------------------------------------------------------------- #


class SessionStartTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(os.path.realpath(temporary.name))
        cls.project = cls.root / "project"
        for name in (README_NAME, SESSION_START_HOOK.INSTRUCTION_FILE_NAME):
            write_text(cls.project / name, f"# {name}\n")
        modules = [LoadedModule(FIXTURE_MODULE), LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(cls.root, BRAND, modules, profile_name="bakery", platform=machine_platform(platform.system()))
        cls.home, cls.engine, cls.result = wiring.home, wiring.engine, wiring.result
        cls.wired = cls.result.wired_folder
        cls.log_path = cls.wired / WIRING_LOG_FILE_NAME

    def settings(self) -> dict:
        """Read the settings file of the wired folder."""
        return json.loads((self.wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))

    def run_hook(self, source: str, launched: bool) -> str:
        """Run the handed hook as the agent runs it, in a session that a launcher started on the wired folder or in one with no session variable, and give its output."""
        hook = SESSION_START_HOOK.session_start_hook(str(self.engine), MODULE_NAME, str(self.wired))
        self.assertIn(hook, self.settings()["hooks"][SESSION_START_HOOK.SESSION_START_EVENT])
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        if launched:
            environment[LAUNCHED_WIRED_FOLDER_VARIABLE] = str(self.wired)
        event = {"session_id": SESSION_ID, "cwd": str(self.project), "source": source, "hook_event_name": SESSION_START_HOOK.SESSION_START_EVENT}
        done = subprocess.run(
            ["bash", "-c", hook["hooks"][0]["command"]],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            env=environment,
            timeout=TIMEOUT_SECONDS,
        )
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout

    def logged_issues(self) -> list:
        """Read the issues of the wiring's log."""
        return json.loads(self.log_path.read_text(encoding="utf-8"))["issues"]

    # The Wiring Run //

    def test_the_wiring_has_only_the_listed_issues_and_writes_the_allow_rules_of_the_report(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), EXPECTED_ISSUES)
        rules = SESSION_START_HOOK.report_allow_rules(str(self.engine), str(self.wired), MODULE_NAME)
        self.assertTrue(set(rules) <= set(self.settings()["permissions"]["allow"]))

    # The Hook //

    def test_a_launched_start_reads_the_log_and_a_start_with_no_launcher_wires_again(self) -> None:
        log = json.loads(self.log_path.read_text(encoding="utf-8"))
        log["issues"] = [MARKER_ISSUE]
        write_text(self.log_path, json.dumps(log))

        started = self.run_hook("startup", launched=True)
        self.assertIn(issue_line(MARKER_ISSUE), started)
        self.assertEqual(self.logged_issues(), [MARKER_ISSUE])
        self.assertIn(f"given {' '.join(FIXTURE_CONNECTORS.GREET_ARGUMENTS)}; folder {self.project}; session {SESSION_ID}", started)
        documents = [line for line in started.splitlines() if line.startswith(f"- {self.project}")]
        self.assertEqual(documents, [f"- {self.project / SESSION_START_HOOK.INSTRUCTION_FILE_NAME}", f"- {self.project / README_NAME}"])

        unlaunched = self.run_hook("startup", launched=False)
        self.assertNotIn(issue_line(MARKER_ISSUE), unlaunched)
        for issue in EXPECTED_ISSUES:
            self.assertIn(issue_line(issue), unlaunched)
        self.assertEqual(self.logged_issues(), EXPECTED_ISSUES)

    # The Script's Edge Cases //

    def test_the_profile_is_wired_again_unless_a_launcher_started_the_session_on_this_folder_a_moment_ago(self) -> None:
        launched = {LAUNCHED_WIRED_FOLDER_VARIABLE: str(self.wired)}
        self.assertFalse(SESSION_START.wires_again("startup", str(self.wired), launched))
        self.assertFalse(SESSION_START.wires_again("resume", str(self.wired), launched))
        self.assertTrue(SESSION_START.wires_again("compact", str(self.wired), launched))
        self.assertTrue(SESSION_START.wires_again("startup", str(self.wired), {}))
        self.assertTrue(SESSION_START.wires_again("startup", str(self.wired), {LAUNCHED_WIRED_FOLDER_VARIABLE: str(self.root)}))
        self.assertTrue(SESSION_START.wires_again("startup", str(self.wired), {WIRED_FOLDER_VARIABLE: str(self.wired)}))

    def test_an_event_without_a_folder_prints_one_line_in_place_of_the_report_and_exits_zero(self) -> None:
        for event_text in ("not json", json.dumps({"session_id": SESSION_ID})):
            with self.subTest(event_text=event_text):
                printed = io.StringIO()
                with contextlib.redirect_stdout(printed):
                    self.assertEqual(SESSION_START.main([str(self.wired)], {}, event_text), 0)
                self.assertEqual(printed.getvalue(), SESSION_START.failure_line("the event gives no cwd") + "\n")


if __name__ == "__main__":
    unittest.main()
