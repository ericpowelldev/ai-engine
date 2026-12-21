"""Tests of the check `fast-audits`, run in-process in a temporary session: a written file with problems, one without, and one in no module."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import unittest
from pathlib import Path
from typing import Tuple

from lib.files.python_file import load_python_file

MODULE_FOLDER = Path(__file__).resolve().parents[4]
CHECK_FOLDER = MODULE_FOLDER / "content" / "checks" / "fast-audits"
SESSION_CASE_FOLDER = MODULE_FOLDER / "__tests__" / "utils" / "audits"

audit_session_case = load_python_file(SESSION_CASE_FOLDER / "audit_session_case.py", once=True)
make_audit_session = audit_session_case.make_audit_session

# HELPERS ---------------------------------------------------------------- #


def load_check():
    """Import the check's script by its path."""
    spec = importlib.util.spec_from_file_location("maintenance_fast_audits_check", CHECK_FOLDER / "check.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


# VARIABLES ---------------------------------------------------------------- #

CHECK = load_check()

# CORE - TESTS ---------------------------------------------------------------- #


class FastAuditsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.session = make_audit_session(["notes-handler", "clean-module"])

    @classmethod
    def tearDownClass(cls) -> None:
        cls.session.temporary.cleanup()

    def run_check(self, written: Path) -> Tuple[int, str]:
        """Run the check for a write of the file, giving its exit code and its errors."""
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = CHECK.main({**self.session.environ, CHECK.FILE_VARIABLE: str(written)})
        return code, errors.getvalue()

    def test_a_written_file_with_problems_is_a_finding_with_only_its_own_lines(self) -> None:
        code, errors = self.run_check(self.session.modules["faulty-module"] / "README.md")
        self.assertEqual(code, CHECK.FINDING_EXIT_CODE)
        lines = errors.splitlines()[1:]
        self.assertEqual(sorted(line.split(": ", 1)[0] for line in lines), ["brand_words", "work_markers"])
        self.assertTrue(all("README.md:3" in line for line in lines))

    def test_a_written_file_without_problems_passes(self) -> None:
        self.assertEqual(self.run_check(self.session.modules["clean-module"] / "procedures" / "bake.md"), (0, ""))

    def test_a_file_in_no_module_passes(self) -> None:
        self.assertEqual(self.run_check(self.session.root / "home" / "letter.md"), (0, ""))


if __name__ == "__main__":
    unittest.main()
