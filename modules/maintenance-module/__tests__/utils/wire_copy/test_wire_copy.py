"""Tests of the script `wire-copy`: in a temporary session that loads the module that handles notes, a copy of what a module with a broken note is built on is wired for real in a temporary folder, its issue is printed, and the folder, the audited module, the session, the home folder, and the engine are left as they were."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import shutil
import unittest
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT
from baseline.file_names import LOCAL_FOLDER_NAME
from baseline.launching.variables import BRAND_VARIABLE, ENGINE_ROOT_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE
from lib.files.python_file import load_python_file

MODULE_FOLDER = Path(__file__).resolve().parents[3]
wire_copy = load_python_file(MODULE_FOLDER / "utils" / "wire_copy" / "wire_copy.py", once=True)
audit_session = load_python_file(MODULE_FOLDER / "utils" / "audits" / "audit_session.py", once=True)
audit_session_case = load_python_file(MODULE_FOLDER / "__tests__" / "utils" / "audits" / "audit_session_case.py", once=True)
AuditSession = audit_session_case.AuditSession
BRAND = audit_session_case.BRAND
AUDIT_FIXTURES = audit_session_case.FIXTURES
make_audit_session = audit_session_case.make_audit_session

# CONSTANTS ---------------------------------------------------------------- #

HANDLER = "notes-handler"
BROKEN = "broken-entry-module"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "wire_copy"
BROKEN_NOTE_FILE = Path("content") / "notes" / "broken.json"
VALIDATOR_FILE = AUDIT_FIXTURES / HANDLER / "utils" / "notes" / "validate.py"

# HELPERS ---------------------------------------------------------------- #


def snapshot(folder: Path) -> Dict[str, Tuple[int, int]]:
    """Give every file under a folder with its size and its time of change, or nothing when the folder does not exist."""
    if not folder.is_dir():
        return {}
    return {path.relative_to(folder).as_posix(): (path.stat().st_size, path.stat().st_mtime_ns) for path in sorted(folder.rglob("*")) if path.is_file()}


def run_script(arguments: Sequence[str], environ: Mapping[str, str], temporary_parent: Path) -> Tuple[int, List[str], str]:
    """Run the script in-process, giving its exit code, its printed lines, and its errors."""
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        code = wire_copy.main(list(arguments), environ, temporary_parent)
    return code, output.getvalue().splitlines(), errors.getvalue()


# CORE - TESTS ---------------------------------------------------------------- #


class WireCopyTest(unittest.TestCase):
    session: Optional[AuditSession] = None

    @classmethod
    def setUpClass(cls) -> None:
        """Make a session that loads the module that handles notes, copy in the module with a broken note, take the snapshots, and run the script once."""
        cls.session = make_audit_session([HANDLER])
        cls.addClassCleanup(cls.session.temporary.cleanup)
        cls.target = cls.session.root / "modules" / BROKEN
        shutil.copytree(FIXTURES / BROKEN, cls.target)
        cls.copies = cls.session.root / "copies"
        cls.copies.mkdir()
        cls.environ = dict(cls.session.environ)
        cls.environ[BRAND_VARIABLE] = BRAND
        cls.watched = [cls.target, Path(cls.environ[ENGINE_ROOT_VARIABLE]), Path(cls.environ["HOME"]), Path(cls.environ[PROFILE_FOLDER_VARIABLE]), cls.session.wired, ENGINE_SOURCE_ROOT / LOCAL_FOLDER_NAME]
        cls.before = [snapshot(folder) for folder in cls.watched]
        cls.code, cls.lines, cls.errors = run_script([str(cls.target)], cls.environ, cls.copies)

    def test_wire_copy_prints_the_issue_of_the_broken_content_entry(self) -> None:
        validator = load_python_file(VALIDATOR_FILE)
        _entries, problems = validator.validate(str(self.target / BROKEN_NOTE_FILE), {})
        self.assertEqual(self.code, 0, self.errors)
        self.assertTrue(problems)
        self.assertIn(problems[0], "\n".join(self.lines))

    def test_wire_copy_leaves_no_temporary_folder(self) -> None:
        self.assertEqual(list(self.copies.iterdir()), [])

    def test_wire_copy_leaves_the_audited_module_the_session_the_home_and_the_engine_untouched(self) -> None:
        self.assertEqual([snapshot(folder) for folder in self.watched], self.before)

    def test_the_copy_is_wired_for_real_and_then_removed(self) -> None:
        session, problem = audit_session.read_session(self.environ)
        self.assertIsNotNone(session, problem)
        copy = wire_copy.wire_copy(session, audit_session.resolve_target(str(self.target)), BRAND, self.copies)
        self.assertGreater(copy.written, 0)
        self.assertEqual(list(self.copies.iterdir()), [])

    def test_no_brand_exits_with_the_usage_code(self) -> None:
        environ = {key: value for key, value in self.environ.items() if key != BRAND_VARIABLE}
        code, lines, errors = run_script([str(self.target)], environ, self.copies)
        self.assertEqual((code, lines), (USAGE_EXIT_CODE, []))
        self.assertIn(wire_copy.NO_BRAND_PROBLEM, errors)
        self.assertEqual(list(self.copies.iterdir()), [])

    def test_a_folder_without_a_module_exits_with_the_usage_code(self) -> None:
        nothing = self.session.root / "nothing"
        code, lines, errors = run_script([str(nothing)], self.environ, self.copies)
        self.assertEqual((code, lines), (USAGE_EXIT_CODE, []))
        self.assertIn(str(nothing), errors)
        self.assertEqual(list(self.copies.iterdir()), [])

    def test_no_session_exits_with_the_usage_code(self) -> None:
        environ = {key: value for key, value in self.environ.items() if key != WIRED_FOLDER_VARIABLE}
        code, lines, _errors = run_script([str(self.target)], environ, self.copies)
        self.assertEqual((code, lines), (USAGE_EXIT_CODE, []))
        self.assertEqual(list(self.copies.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
