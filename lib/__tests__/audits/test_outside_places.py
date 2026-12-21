"""Tests of the audit `outside_places`: a line that asks for the home folder or names a shell startup file is a candidate, and an ordinary line is not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from lib.audits.outside_places import outside_place_findings

# CONSTANTS ---------------------------------------------------------------- #

# The planted lines are put together here so that no line of this file holds one whole.
HOME_CALL = "Path." + "home()"
EXPAND_CALL = "os.path.expand" + "user('x')"
STARTUP_FILE = "." + "zsh" + "rc"
PROJECT_PROFILE_FOLDER = "." + "profile" + "/"

# CORE - TESTS ---------------------------------------------------------------- #


class OutsidePlacesTest(unittest.TestCase):
    def test_each_line_that_reaches_the_home_folder_or_a_startup_file_is_found(self) -> None:
        lines = [f"base = {HOME_CALL}", "ordinary = 1", f"path = {EXPAND_CALL}", f'rc = "{STARTUP_FILE}"', f'folder = "{PROJECT_PROFILE_FOLDER}"']
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "code.py").write_text("\n".join(lines) + "\n", encoding="utf-8")
            findings = outside_place_findings([folder / "code.py", folder / "missing.py"], folder)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("code.py", 1), ("code.py", 3), ("code.py", 4)])


if __name__ == "__main__":
    unittest.main()
