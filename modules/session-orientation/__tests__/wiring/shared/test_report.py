"""Tests of the orientation report for any brand: a wiring run of a temporary profile that loads a fixture module handing parts and this module, on a temporary engine root and a temporary home, then the script `report` through the entry script of that engine root, and the checks of the options."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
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

from baseline.__tests__.engine_test_helpers import LoadedModule, wire_temporary_profile, write_text
from baseline.issues.issues import Issues
from baseline.launching.path_entry import machine_platform
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, orientation_report_part_problem
from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "shared"
REPORT_FOLDER = MODULE_FOLDER / "utils" / "report"
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "report-notes"
MODULE_NAME = "session-orientation"
FIXTURE_NAME = "report-notes"
BRAND = "brandx"
SESSION_ID = "session-1"
TIMEOUT_SECONDS = 60
HEADING = re.compile(r"^## (.+)$", re.MULTILINE)

# The sibling files that the scripts import by name, taken out of the loaded modules again so that no other test finds them.
SIBLING_NAMES = ("parts_file", "report_text", "start_report")

# HELPERS ---------------------------------------------------------------- #


def load_file(path: Path, name: str, sibling_folder: Path = None):
    """Import a file by its path, with its folder first on the import path when it imports siblings by name, writing no bytecode."""
    if sibling_folder is not None:
        sys.path.insert(0, str(sibling_folder))
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return loaded
    finally:
        sys.dont_write_bytecode = writes_bytecode
        if sibling_folder is not None:
            sys.path.remove(str(sibling_folder))
            for sibling in SIBLING_NAMES:
                sys.modules.pop(sibling, None)


# VARIABLES ---------------------------------------------------------------- #

REPORT_PARTS = load_file(WIRING_FOLDER / "report_parts.py", "session_orientation_report_parts")
FIXTURE_CONNECTORS = load_file(FIXTURE_MODULE / "wiring" / "shared" / "connectors.py", "report_notes_connectors")
PRINT_REPORT = load_file(REPORT_FOLDER / "print_report.py", "session_orientation_print_report", REPORT_FOLDER)
REPORT_TEXT = load_file(REPORT_FOLDER / "report_text.py", "session_orientation_report_text")

# The issues of the wiring: the procedure `orient`, which no brand's wiring of the run writes, and the value of the fixture module that is no part.
EXPECTED_ISSUES = [
    {"source": "contribution procedures", "message": "no loaded module reads it, so it is ignored"},
    {
        "source": f"module {MODULE_NAME}",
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
        modules = [LoadedModule(FIXTURE_MODULE, name=FIXTURE_NAME), LoadedModule(MODULE_FOLDER, name=MODULE_NAME)]
        wiring = wire_temporary_profile(cls.root, BRAND, modules, profile_name="bakery", platform=machine_platform(platform.system()))
        cls.home, cls.engine, cls.result = wiring.home, wiring.engine, wiring.result

    # The Wiring Run //

    def test_the_wiring_has_only_the_listed_issues(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), EXPECTED_ISSUES)

    def test_the_parts_file_lists_the_handed_parts_then_the_entry_documents_with_only_the_readme(self) -> None:
        data = json.loads((self.result.wired_folder / REPORT_PARTS._parts_file_module().parts_file_path(MODULE_NAME)).read_text(encoding="utf-8"))
        self.assertEqual([part["name"] for part in data["parts"]], ["notes", "empty", "greeting", "broken", REPORT_PARTS.ENTRY_DOCUMENTS_PART_NAME])
        self.assertEqual(data["parts"][-1]["arguments"], [REPORT_PARTS.README_NAME])

    # The Script `report` //

    def test_the_report_script_wires_again_and_prints_each_part_with_its_script_run_on_the_folder(self) -> None:
        environment = {
            "HOME": str(self.home),
            "PATH": os.environ.get("PATH", ""),
            "PYTHONDONTWRITEBYTECODE": "1",
            WIRED_FOLDER_VARIABLE: str(self.result.wired_folder),
            SESSION_ID_VARIABLE: SESSION_ID,
        }
        done = subprocess.run(
            ["bash", str(self.engine / "baseline" / "scripts" / "run.sh"), "run", MODULE_NAME, "report", str(self.project)],
            capture_output=True,
            text=True,
            env=environment,
            timeout=TIMEOUT_SECONDS,
        )
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        report = done.stdout
        self.assertEqual(HEADING.findall(report), [REPORT_TEXT.PART_NAME_ISSUES, "notes", "greeting", "broken", REPORT_PARTS.ENTRY_DOCUMENTS_PART_NAME])
        issue_lines = [line for line in report.splitlines() if line.startswith(REPORT_TEXT.ISSUE_LINE_START)][: len(EXPECTED_ISSUES)]
        self.assertEqual(issue_lines, [f"- {issue['source']}: {issue['message']}" for issue in EXPECTED_ISSUES])
        self.assertIn(FIXTURE_CONNECTORS.NOTES_TEXT, report)
        self.assertIn(f"given {' '.join(FIXTURE_CONNECTORS.GREET_ARGUMENTS)}; folder {self.project}; session {SESSION_ID}", report)
        self.assertIn("exited with code 3: the oven is cold", report)
        self.assertIn(f"- {self.project / 'README.md'}", report)

    def test_the_report_script_refuses_a_session_without_a_wired_folder(self) -> None:
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            self.assertEqual(PRINT_REPORT.main([str(self.project)], {}), USAGE_EXIT_CODE)
        self.assertIn(WIRED_FOLDER_VARIABLE, said.getvalue())

    # The Options //

    def test_options_of_the_wrong_kind_are_issues_and_then_every_part_shows_uncut(self) -> None:
        issues = Issues()
        context = SimpleNamespace(module=MODULE_NAME, issues=issues, options={"shown_parts": "notes", "part_chars": -1})
        self.assertEqual((REPORT_PARTS.shown_parts_option(context), REPORT_PARTS.part_chars_option(context)), ([], 0))
        self.assertEqual([issue["source"] for issue in issues.as_dicts()], [f"module {MODULE_NAME}"] * 2)


if __name__ == "__main__":
    unittest.main()
