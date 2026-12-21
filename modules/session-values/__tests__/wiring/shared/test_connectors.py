"""Tests of the part `values` of the orientation report: a wiring run of a temporary profile that loads this module and the orientation report's module for a made-up brand, on a temporary engine root and a temporary home, then the script `report` through the entry script of that engine root."""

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

from baseline.__tests__.engine_test_helpers import LoadedModule, wire_temporary_profile, write_text
from baseline.launching.machine import machine_platform
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.wired_folder.places import read_places
from lib.files.python_file import load_python_file
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME
from lib.sessions.values import SESSION_ID_VARIABLE, set_value

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
ORIENTATION_MODULE = MODULE_FOLDER.parent / "session-orientation"
BRAND = "brandx"
SESSION_ID = "session-1"
EMPTY_SESSION_ID = "session-2"
FLOW = "swap-day"
TIMEOUT_SECONDS = 60
HEADING = re.compile(r"^## (.+)$", re.MULTILINE)
CONNECTORS = load_python_file(MODULE_FOLDER / "wiring" / "shared" / "connectors.py", "session_values_shared_connectors")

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
            [LoadedModule(MODULE_FOLDER), LoadedModule(ORIENTATION_MODULE)],
            platform=machine_platform(platform.system()),
        )
        cls.engine, cls.home, cls.result = wiring.engine, wiring.home, wiring.result
        set_value(Path(read_places(cls.result.wired_folder).state_folder), SESSION_ID, "flow", FLOW)

    def report(self, session_id: str) -> str:
        """Run the script `report` of the orientation report's module through the entry script of the temporary engine root for a session, and give its output."""
        done = subprocess.run(
            [sys.executable, str(self.engine / ENTRY_SCRIPT_FILE_NAME), "run", str(ORIENTATION_MODULE), "report", str(self.project)],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            env={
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


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
