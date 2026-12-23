"""Tests of the start of a Claude session: a wiring run of a temporary profile that loads a fixture module handing parts, this module, and the brand's agent module, on a temporary engine root and a temporary home, then the handed hook run as the agent runs it, through the entry script of that engine root, with a sample of the event's input, reading the issues from the wiring's log and writing nothing."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Dict

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, module_source, wire_temporary_profile, wiring_file, write_text
from baseline.file_names import WIRING_LOG_PATH
from baseline.features.launching.machine import machine_platform
from baseline.features.launching.variables import LAUNCHED_WIRED_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, orientation_report_part_problem
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
WIRING_FOLDER = MODULE_FOLDER / "features" / "orientation" / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
MODULE_NAME = path_key(MODULE_FOLDER)
FIXTURE_NAME = "report-notes"
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "orientation" / FIXTURE_NAME
SETTINGS_FILE_NAME = "settings.json"
README_NAME = "README.md"
SESSION_ID = "session-1"
TIMEOUT_SECONDS = 60
MARKER_ISSUE = {"source": "marker", "message": "read from the log"}

# VARIABLES ---------------------------------------------------------------- #

SESSION_START = wiring_file(MODULE_FOLDER, "values", BRAND, "session_start")
SESSION_START_HOOK = wiring_file(MODULE_FOLDER, "values", BRAND, "session_start_hook")
INSTRUCTION_FILE_NAME = wiring_file(MODULE_FOLDER, "orientation", BRAND, "instruction_file").INSTRUCTION_FILE_NAME
FIXTURE_CONNECTORS = wiring_file(FIXTURE_MODULE, "notes", "shared", "connectors")
DEFAULT_UNUSED_DAYS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]["cleanup"]["unused_days"]

# The issues of the wiring: the value of the fixture module that is no part.
EXPECTED_ISSUES = [
    {
        "source": module_source(MODULE_FOLDER),
        "message": f"the handoff {ORIENTATION_REPORT_PART}: {orientation_report_part_problem(FIXTURE_CONNECTORS.NOT_A_PART)}, so it is left out",
    }
]

# HELPERS ---------------------------------------------------------------- #


def issue_line(issue: Dict[str, str]) -> str:
    """Give the line of an issue in the report."""
    return f"- {issue['source']}: {issue['message']}"

# CORE - TESTS ---------------------------------------------------------------- #


class SessionStartTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(os.path.realpath(temporary.name))
        cls.project = cls.root / "project"
        for name in (README_NAME, INSTRUCTION_FILE_NAME):
            write_text(cls.project / name, f"# {name}\n")
        modules = [LoadedModule(FIXTURE_MODULE), LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(cls.root, BRAND, modules, profile_name="bakery", platform=machine_platform(platform.system()))
        cls.home, cls.engine, cls.result = wiring.home, wiring.engine, wiring.result
        cls.wired = cls.result.wired_folder
        cls.log_path = cls.wired / WIRING_LOG_PATH

    def settings(self) -> dict:
        """Read the settings file of the wired folder."""
        return json.loads((self.wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))

    def run_hook(self, source: str, launched: bool) -> str:
        """Run the handed hook as the agent runs it, in a session that a launcher started on the wired folder or in one with no session variable, and give its output."""
        hook = SESSION_START_HOOK.session_start_hook(str(self.engine), str(self.wired), str(MODULE_FOLDER), SESSION_START_HOOK.FEATURES_IN_ORDER, DEFAULT_UNUSED_DAYS)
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

    def wired_files(self) -> dict:
        """Read every file of the wired folder by its relative path."""
        return {path: (self.wired / path).read_bytes() for path in files_under(self.wired)}

    # The Wiring Run //

    def test_the_wiring_has_only_the_listed_issues(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), EXPECTED_ISSUES)

    # The Hook //

    def test_every_start_reads_the_log_and_leaves_the_wired_folder_unchanged(self) -> None:
        log = json.loads(self.log_path.read_text(encoding="utf-8"))
        log["issues"] = [MARKER_ISSUE]
        write_text(self.log_path, json.dumps(log))
        before = self.wired_files()
        for source, launched in (("startup", True), ("resume", False), ("compact", True)):
            with self.subTest(source=source, launched=launched):
                printed = self.run_hook(source, launched)
                self.assertIn(issue_line(MARKER_ISSUE), printed)
                for issue in EXPECTED_ISSUES:
                    self.assertNotIn(issue_line(issue), printed)
                self.assertIn(f"given {' '.join(FIXTURE_CONNECTORS.GREET_ARGUMENTS)}; folder {self.project}; session {SESSION_ID}", printed)
                documents = [line for line in printed.splitlines() if line.startswith(f"- {self.project}")]
                self.assertEqual(documents, [f"- {self.project / INSTRUCTION_FILE_NAME}", f"- {self.project / README_NAME}"])
                self.assertEqual(self.wired_files(), before)

    # The Script's Edge Cases //

    def test_an_event_without_a_folder_prints_one_line_in_place_of_the_report_and_exits_zero(self) -> None:
        for event_text in ("not json", json.dumps({"session_id": SESSION_ID})):
            with self.subTest(event_text=event_text):
                printed = io.StringIO()
                with contextlib.redirect_stdout(printed):
                    self.assertEqual(SESSION_START.main((SESSION_START_HOOK.ORIENTATION_FEATURE,), {WIRED_FOLDER_VARIABLE: str(self.wired)}, event_text), 0)
                self.assertEqual(printed.getvalue(), SESSION_START.failure_line("the event gives no cwd") + "\n")


if __name__ == "__main__":
    unittest.main()
