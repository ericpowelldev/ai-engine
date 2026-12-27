"""Tests of the parts `values` and `session notes` of the orientation report: a wiring run of a temporary profile that loads this module and the orientation report's module for a made-up brand, on a temporary engine root and a temporary home, then the script `report` through the entry script of that engine root."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import platform
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.__tests__.engine_test_helpers import LoadedModule, wire_temporary_profile, write_text, wiring_file
from baseline.features.launching.machine import machine_platform
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.wired_folder.places import read_places
from lib.__tests__.environments import system_variables
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME
from lib.sessions.folders import find_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE, set_value

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
REPORT_SCRIPT = "content/skills/orient/scripts/report.py"
BRAND = "brandx"
SESSION_ID = "session-1"
EMPTY_SESSION_ID = "session-2"
FLOW = "swap-day"
NOTES_FILE_NAME = "notes.md"
TIMEOUT_SECONDS = 60
HEADING = re.compile(r"^## (.+)$", re.MULTILINE)
CONNECTORS = wiring_file(MODULE_FOLDER, "values", "shared", "connectors")

# HELPERS ---------------------------------------------------------------- #


def part_lines(report: str, name: str) -> List[str]:
    """Give the lines of one part of a printed report, between its heading and the next heading, or an empty list when the report has no such part."""
    lines = report.splitlines()
    if f"## {name}" not in lines:
        return []
    found: List[str] = []
    for line in lines[lines.index(f"## {name}") + 1 :]:
        if HEADING.match(line):
            break
        if line.strip():
            found.append(line)
    return found


# CORE - TESTS ---------------------------------------------------------------- #


class ValuesPartTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(os.path.realpath(temporary.name))
        cls.project = cls.root / "project"
        write_text(cls.project / "README.md", "# The project\n")
        wiring = wire_temporary_profile(
            cls.root,
            BRAND,
            [LoadedModule(MODULE_FOLDER)],
            platform=machine_platform(platform.system()),
        )
        cls.engine, cls.home, cls.result = wiring.engine, wiring.home, wiring.result
        set_value(Path(read_places(cls.result.wired_folder).sessions_folder), SESSION_ID, "flow", FLOW)

    def report(self, session_id: str) -> str:
        """Run the script `report` of the skill `orient` through the entry script of the temporary engine root for a session, and give its output."""
        done = subprocess.run(
            [sys.executable, str(self.engine / ENTRY_SCRIPT_FILE_NAME), "run", str(MODULE_FOLDER), REPORT_SCRIPT, str(self.project)],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            env={
                **system_variables(),
                "HOME": str(self.home),
                "PATH": os.environ.get("PATH", ""),
                "PYTHONDONTWRITEBYTECODE": "1",
                WIRED_FOLDER_VARIABLE: str(self.result.wired_folder),
                SESSION_ID_VARIABLE: session_id,
            },
        )
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout

    def test_the_wiring_has_no_issue(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), [])

    def test_a_kept_value_shows_as_a_line_of_the_part_values(self) -> None:
        lines = part_lines(self.report(SESSION_ID), CONNECTORS.PART_NAME)
        self.assertIn(f"flow: {FLOW}", lines)

    def test_a_session_with_no_value_has_no_part_values(self) -> None:
        self.assertNotIn(CONNECTORS.PART_NAME, HEADING.findall(self.report(EMPTY_SESSION_ID)))

    def test_open_notes_show_in_their_part_and_not_for_a_session_that_no_folder_ties_to_them(self) -> None:
        note = "the oven list is not confirmed"
        write_text(find_session_folder(Path(read_places(self.result.wired_folder).sessions_folder), SESSION_ID) / NOTES_FILE_NAME, note)
        self.assertIn(note, part_lines(self.report(SESSION_ID), CONNECTORS.NOTES_PART_NAME))
        self.assertNotIn(CONNECTORS.NOTES_PART_NAME, HEADING.findall(self.report(EMPTY_SESSION_ID)))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
