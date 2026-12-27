"""Tests of the orientation report for any brand: a wiring run of a temporary profile that loads a fixture module handing parts and this module, on a temporary engine root and a temporary home, then the script `report` through the entry script of that engine root, and the checks of the options."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from baseline.__tests__.engine_test_helpers import LoadedModule, files_under, module_source, wire_temporary_profile, write_text, wiring_file
from baseline.features.issues.issues import Issues
from baseline.features.launching.machine import machine_platform
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.entry.script_output import USAGE_EXIT_CODE
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import read_places
from lib.__tests__.environments import system_variables
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part, build_text_part, orientation_report_part_problem
from lib.names.names import path_key
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME
from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
REPORT_SCRIPT = "content/skills/orient/scripts/report.py"
REPORT_FOLDER = MODULE_FOLDER / "features" / "orientation"
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "orientation" / "report-notes"
MODULE_NAME = "session"
MODULE_KEY = path_key(MODULE_FOLDER)
FIXTURE_NAME = "report-notes"
BRAND = "brandx"
SESSION_ID = "session-1"
TIMEOUT_SECONDS = 60
HEADING = re.compile(r"^## (.+)$", re.MULTILINE)

# VARIABLES ---------------------------------------------------------------- #

REPORT_PARTS = wiring_file(MODULE_FOLDER, "orientation", "shared", "report_parts")
FIXTURE_CONNECTORS = wiring_file(FIXTURE_MODULE, "notes", "shared", "connectors")
VALUES_CONNECTORS = wiring_file(MODULE_FOLDER, "values", "shared", "connectors")
VALUES_PART_NAME, NOTES_PART_NAME = VALUES_CONNECTORS.PART_NAME, VALUES_CONNECTORS.NOTES_PART_NAME
PARTS_FILE = import_module_file(REPORT_FOLDER / "parts_file.py")
PRINT_REPORT = import_module_file(MODULE_FOLDER / REPORT_SCRIPT)
START_REPORT = import_module_file(REPORT_FOLDER / "start_report.py")
REPORT_TEXT = import_module_file(REPORT_FOLDER / "report_text.py")

# The issues of the wiring: the value of the fixture module that is no part.
EXPECTED_ISSUES = [
    {
        "source": module_source(MODULE_FOLDER),
        "message": f"the handoff {ORIENTATION_REPORT_PART}: {orientation_report_part_problem(FIXTURE_CONNECTORS.NOT_A_PART)}, so it is left out",
    }
]

# CORE - TESTS ---------------------------------------------------------------- #


class ReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(os.path.realpath(temporary.name))
        cls.project = cls.root / "project"
        write_text(cls.project / "README.md", "# The project\n")
        modules = [LoadedModule(FIXTURE_MODULE), LoadedModule(MODULE_FOLDER)]
        wiring = wire_temporary_profile(cls.root, BRAND, modules, profile_name="bakery", platform=machine_platform(platform.system()))
        cls.home, cls.engine, cls.result = wiring.home, wiring.engine, wiring.result

    # The Wiring Run //

    def test_the_wiring_has_only_the_listed_issues(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), EXPECTED_ISSUES)

    def test_the_parts_file_lists_the_handed_parts_then_the_entry_documents_with_only_the_readme(self) -> None:
        data = json.loads((self.result.wired_folder / read_places(self.result.wired_folder).wired_module_file(MODULE_KEY, PARTS_FILE.PARTS_FILE_NAME)).read_text(encoding="utf-8"))
        self.assertEqual([part["name"] for part in data["parts"]], ["notes", "empty", "greeting", "broken", VALUES_PART_NAME, NOTES_PART_NAME, REPORT_PARTS.ENTRY_DOCUMENTS_PART_NAME])
        self.assertEqual(data["parts"][-1]["arguments"], [REPORT_PARTS.README_NAME])
        scripts = [part for part in data["parts"] if "script" in part]
        self.assertEqual([part["name"] for part in scripts], ["greeting", "broken", VALUES_PART_NAME, NOTES_PART_NAME, REPORT_PARTS.ENTRY_DOCUMENTS_PART_NAME])
        self.assertTrue(all("module" not in part and Path(part["module_folder"]).is_dir() for part in scripts))
        self.assertEqual(scripts[-1]["module_folder"], str(MODULE_FOLDER))

    # The Script `report` //

    def test_the_report_script_prints_the_header_the_logged_issues_and_each_part_and_writes_nothing(self) -> None:
        empty_path = self.root / "empty-path"
        empty_path.mkdir()
        environment = {
            **system_variables(),
            "HOME": str(self.home),
            "PATH": str(empty_path),
            "PYTHONDONTWRITEBYTECODE": "1",
            WIRED_FOLDER_VARIABLE: str(self.result.wired_folder),
            SESSION_ID_VARIABLE: SESSION_ID,
        }
        before = {path: (self.result.wired_folder / path).read_bytes() for path in files_under(self.result.wired_folder)}
        done = subprocess.run(
            [sys.executable, str(self.engine / ENTRY_SCRIPT_FILE_NAME), "run", str(MODULE_FOLDER), REPORT_SCRIPT, str(self.project)],
            capture_output=True,
            text=True,
            env=environment,
            timeout=TIMEOUT_SECONDS,
        )
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        report = done.stdout
        self.assertTrue(report.startswith(REPORT_TEXT.header_text(str(self.project))))
        self.assertEqual(HEADING.findall(report), [REPORT_TEXT.PART_NAME_ISSUES, "notes", "greeting", "broken", REPORT_PARTS.ENTRY_DOCUMENTS_PART_NAME])
        issue_lines = [line for line in report.splitlines() if line.startswith(REPORT_TEXT.ISSUE_LINE_START)][: len(EXPECTED_ISSUES)]
        self.assertEqual(issue_lines, [f"- {issue['source']}: {issue['message']}" for issue in EXPECTED_ISSUES])
        self.assertIn(FIXTURE_CONNECTORS.NOTES_TEXT, report)
        self.assertIn(f"given {' '.join(FIXTURE_CONNECTORS.GREET_ARGUMENTS)}; folder {self.project}; session {SESSION_ID}", report)
        self.assertIn("exited with code 3: the oven is cold", report)
        self.assertIn(f"- {self.project / 'README.md'}", report)
        self.assertEqual({path: (self.result.wired_folder / path).read_bytes() for path in files_under(self.result.wired_folder)}, before)

    def test_the_report_script_refuses_a_session_without_a_wired_folder(self) -> None:
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            self.assertEqual(PRINT_REPORT.main([str(self.project)], {}), USAGE_EXIT_CODE)
        self.assertIn(WIRED_FOLDER_VARIABLE, said.getvalue())

    # The Time Budget //

    def test_script_parts_after_the_spent_budget_give_the_failure_line_and_text_parts_still_show(self) -> None:
        wired_folder = self.result.wired_folder
        parts = [
            build_script_part("slow", str(FIXTURE_MODULE), "sleeps"),
            build_script_part("greeting", str(FIXTURE_MODULE), "greet"),
            build_text_part("notes", FIXTURE_CONNECTORS.NOTES_TEXT),
        ]
        start = START_REPORT.SessionStart(wired_folder, str(self.project), SESSION_ID)
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1", WIRED_FOLDER_VARIABLE: str(wired_folder)}
        # The report starts at time 0, the slow part starts with the whole budget left, and the next part starts after the budget is spent.
        readings = iter([0, 0, 5])
        with mock.patch.object(START_REPORT, "REPORT_BUDGET_SECONDS", 1):
            texts = START_REPORT.part_texts(parts, read_places(wired_folder), start, environment, clock=lambda: next(readings))
        self.assertEqual([text["name"] for text in texts], ["slow", "greeting", "notes"])
        self.assertIn("its script ran over 1 seconds", texts[0]["text"])
        self.assertIn("the report ran out of time", texts[1]["text"])
        self.assertEqual(texts[2]["text"], FIXTURE_CONNECTORS.NOTES_TEXT)

    # The Limits //

    def test_the_parts_file_carries_both_limits_of_the_report(self) -> None:
        written = {}
        context = SimpleNamespace(
            module_key=MODULE_NAME,
            module_folder=str(MODULE_FOLDER),
            handoffs=SimpleNamespace(get=lambda name: []),
            options={"orientation": {"shown_parts": []}},
            option_defaults={"orientation": {"shown_parts": []}},
            limits={"session_report": {"part": 40, "total": 90}},
            places=SimpleNamespace(wired_module_file=lambda key, name: name),
            writer=SimpleNamespace(write=written.__setitem__),
        )
        REPORT_PARTS.write_report_parts(context)
        data = json.loads(written[PARTS_FILE.PARTS_FILE_NAME])
        self.assertEqual((data["part_chars"], data["total_chars"]), (40, 90))

    # The Options //

    def test_an_option_of_the_wrong_kind_is_an_issue_and_then_every_part_shows(self) -> None:
        issues = Issues()
        context = SimpleNamespace(module_key=MODULE_NAME, issues=issues, options={"orientation": {"shown_parts": "notes"}}, option_defaults={"orientation": {"shown_parts": []}})
        self.assertEqual(REPORT_PARTS.shown_parts_option(context), [])
        self.assertEqual([issue["source"] for issue in issues.as_dicts()], [f"module {MODULE_NAME}"])

    def test_a_malformed_group_of_the_option_is_one_issue(self) -> None:
        issues = Issues()
        context = SimpleNamespace(module_key=MODULE_NAME, issues=issues, options={"orientation": "notes"}, option_defaults={"orientation": {"shown_parts": []}})
        self.assertEqual(REPORT_PARTS.shown_parts_option(context), [])
        self.assertEqual(len(issues.as_dicts()), 1)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
