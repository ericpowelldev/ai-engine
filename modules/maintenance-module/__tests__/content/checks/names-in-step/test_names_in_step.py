"""Tests of the check `names-in-step`, run in-process in a temporary session: the first run records the names, a removed name still named elsewhere is a finding, and outside a session the check passes."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import unittest
from pathlib import Path
from typing import Tuple

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file

MODULE_FOLDER = Path(__file__).resolve().parents[4]
CHECK_FOLDER = MODULE_FOLDER / "content" / "checks" / "names-in-step"
SESSION_CASE_FOLDER = MODULE_FOLDER / "__tests__" / "utils" / "audits"

audit_session_case = load_python_file(SESSION_CASE_FOLDER / "audit_session_case.py", once=True)
make_audit_session = audit_session_case.make_audit_session

# HELPERS ---------------------------------------------------------------- #


def load_check():
    """Import the check's script by its path."""
    spec = importlib.util.spec_from_file_location("maintenance_names_in_step_check", CHECK_FOLDER / "check.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


# VARIABLES ---------------------------------------------------------------- #

CHECK = load_check()

# CORE - TESTS ---------------------------------------------------------------- #


class NamesInStepTest(unittest.TestCase):
    def setUp(self) -> None:
        self.session = make_audit_session(["notes-handler", "clean-module"])
        self.addCleanup(self.session.temporary.cleanup)
        self.handler = self.session.modules["notes-handler"]

    def run_check(self, written: Path, without_session: bool = False) -> Tuple[int, str]:
        """Run the check for a write of the file, giving its exit code and its errors."""
        environ = {**self.session.environ, CHECK.FILE_VARIABLE: str(written)}
        if without_session:
            environ.pop(WIRED_FOLDER_VARIABLE)
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = CHECK.main(environ)
        return code, errors.getvalue()

    def test_a_removed_procedure_that_another_module_names_is_a_finding_after_the_first_run(self) -> None:
        procedure = self.handler / "procedures" / "knead.md"
        self.assertEqual(self.run_check(procedure), (0, ""))
        procedure.unlink()
        code, errors = self.run_check(self.handler / "content" / "notes" / "shop.json")
        self.assertEqual(code, CHECK.FINDING_EXIT_CODE)
        self.assertEqual(errors.splitlines()[1:], ["knead: clean-module: procedures/bake.md:7: procedure"])
        self.assertEqual(self.run_check(self.handler / "content" / "notes" / "shop.json"), (0, ""))

    def test_a_file_outside_the_watched_folders_or_outside_a_session_passes_and_records_nothing(self) -> None:
        self.assertEqual(self.run_check(self.handler / "module.json"), (0, ""))
        self.assertEqual(self.run_check(self.handler / "procedures" / "knead.md", without_session=True), (0, ""))
        record_folder = Path(self.session.wired).parent / "profiles"
        self.assertEqual([path for path in record_folder.rglob(f"{CHECK.RECORD_FOLDER_NAME}/*")], [])


if __name__ == "__main__":
    unittest.main()
