"""Tests of the scan for markers of unfinished work."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

# VARIABLES ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[4]
work_markers = import_module_file(MODULE_FOLDER / "features" / "audits" / "rules" / "work_markers.py")

# CORE - WORK MARKER TESTS ---------------------------------------------------------------- #


class WorkMarkersTest(unittest.TestCase):
    def test_only_a_marker_that_is_a_whole_upper_case_word_is_found(self) -> None:
        marker = "TO" "DO"
        lines = [f"{marker}: oil the hinge.", f"Oil the hinge ({marker}).", marker.lower(), f"{marker}S", "Oil the hinge."]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "hinge.md"
            path.write_text("\n".join(lines), encoding="utf-8")
            found = work_markers.work_marker_findings([path], Path(folder))
        self.assertEqual([(finding.path, finding.line) for finding in found], [("hinge.md", 1), ("hinge.md", 2)])


if __name__ == "__main__":
    unittest.main()
