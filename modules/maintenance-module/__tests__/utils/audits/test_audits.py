"""Tests of the scripted audits: the script `audits` run in-process in a temporary session, on a module with nothing wrong and on a module with a fault for each audit, with the audits chosen by name or by the option, and without a session."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import sys
import unittest
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.names.names import path_key

MODULE_FOLDER = Path(__file__).resolve().parents[3]
AUDITS_FOLDER = MODULE_FOLDER / "utils" / "audits"

run_audits = load_python_file(AUDITS_FOLDER / "run_audits.py", once=True)
audit_session_case = load_python_file(Path(__file__).resolve().parent / "audit_session_case.py", once=True)
BRAND = audit_session_case.BRAND
TEST_TIMEOUT_SECONDS = audit_session_case.TEST_TIMEOUT_SECONDS
AuditSession = audit_session_case.AuditSession
make_audit_session = audit_session_case.make_audit_session

# CONSTANTS ---------------------------------------------------------------- #

CLEAN = "clean-module"
FAULTY = "faulty-module"
HANDLER = "notes-handler"

# VARIABLES ---------------------------------------------------------------- #

session: Optional[AuditSession] = None
faulty_lines: List[str] = []

# HELPERS ---------------------------------------------------------------- #


def run_script(arguments: Sequence[str], environ: Mapping[str, str]) -> Tuple[int, List[str], str]:
    """Run the script in-process, giving its exit code, its printed lines, and its errors."""
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        code = run_audits.main(list(arguments), environ)
    return code, output.getvalue().splitlines(), errors.getvalue()


def by_audit(lines: List[str]) -> Dict[str, List[str]]:
    """Group finding lines by the audit that starts each."""
    grouped: Dict[str, List[str]] = {}
    for line in lines:
        grouped.setdefault(line.split(": ", 1)[0], []).append(line)
    return grouped


def setUpModule() -> None:
    """Make the shared session, which loads the module that handles notes and the clean module, and run every audit on the faulty module once."""
    global session, faulty_lines
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    session = make_audit_session([HANDLER, CLEAN])
    code, faulty_lines, errors = run_script([str(session.modules[FAULTY])], session.environ)
    sys.dont_write_bytecode = writes_bytecode
    assert code == 0, errors


def tearDownModule() -> None:
    """Remove the shared session."""
    session.temporary.cleanup()


# CORE - TESTS ---------------------------------------------------------------- #


class CleanModuleTest(unittest.TestCase):
    def test_a_loaded_module_with_nothing_wrong_given_by_its_folder_prints_nothing(self) -> None:
        code, lines, errors = run_script([str(session.modules[CLEAN])], session.environ)
        self.assertEqual((code, lines, errors), (0, [], ""))

    def test_a_module_given_by_a_name_is_refused(self) -> None:
        code, lines, errors = run_script([CLEAN], session.environ)
        self.assertNotEqual(code, 0)
        self.assertEqual(lines, [])
        self.assertIn(CLEAN, errors)


class FaultyModuleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.found = by_audit(faulty_lines)

    def test_every_audit_finds_its_fault(self) -> None:
        self.assertEqual(sorted(self.found), sorted(run_audits.AUDITS))

    def test_layout_finds_the_missing_file_the_stray_entries_the_declared_field_the_untested_topic_the_misplaced_fixtures_and_the_bad_item(self) -> None:
        text = "\n".join(self.found["layout"])
        for expected in ("MAINTENANCE.md: the module has no MAINTENANCE.md", "scratch: a module has no such", "module.json: a module has no field type", "wiring/stray.md", "utils/run.py: utils/ holds only topic folders", "utils/topic: the topic has scripts", "utils/topic/__fixtures__: __fixtures__ belongs at the module's root", "audit/items.json: audit item 2"):
            self.assertIn(expected, text)
        self.assertEqual(len(self.found["layout"]), 8)

    def test_brand_words_reads_the_brand_from_the_wiring_folder_and_finds_it_in_the_readme_and_the_docs(self) -> None:
        text = "\n".join(self.found["brand_words"])
        for expected in (f"README.md:3: the word {BRAND} names a brand", f"docs/agent.md:3: the word {BRAND} names a brand"):
            self.assertIn(expected, text)
        self.assertEqual(len(self.found["brand_words"]), 2)

    def test_name_clashes_names_the_other_module_that_defines_the_entry(self) -> None:
        self.assertEqual(self.found["name_clashes"], [f"name_clashes: the notes entry Proofing is also defined by {path_key(session.modules[HANDLER])}"])

    def test_the_options_table_differs_from_the_declared_defaults(self) -> None:
        self.assertEqual(len(self.found["options_table"]), 1)

    def test_references_finds_each_link_and_placeholder_that_names_nothing(self) -> None:
        text = "\n".join(self.found["references"])
        for expected in ("procedure nowhere", "docs/first.md#Missing has no such heading", "../outside.md leads outside", "script absent", "env SECRET_KEY is a secret", "env NOT_SET is not an env", "the see Nowhere"):
            self.assertIn(expected, text)
        self.assertEqual(len(self.found["references"]), 7)

    def test_repeated_lines_finds_the_line_of_both_documents(self) -> None:
        self.assertEqual(len(self.found["repeated_lines"]), 1)
        self.assertIn("docs/first.md:3", self.found["repeated_lines"][0])
        self.assertIn("docs/second.md:3", self.found["repeated_lines"][0])

    def test_tests_finds_the_failing_file_and_the_one_over_the_time_limit(self) -> None:
        text = "\n".join(self.found["tests"])
        self.assertIn("test_failing.py: the run failed", text)
        self.assertIn(f"test_hanging.py: the run went over {TEST_TIMEOUT_SECONDS} seconds", text)

    def test_validity_reports_the_wiring_issue_of_the_module_that_the_profile_does_not_load(self) -> None:
        self.assertTrue(self.found["validity"])
        self.assertTrue(all(FAULTY in line for line in self.found["validity"]))
        self.assertIn("notes.txt", "\n".join(self.found["validity"]))

    def test_work_markers_finds_the_marker(self) -> None:
        self.assertEqual(len(self.found["work_markers"]), 1)
        self.assertIn("README.md:3", self.found["work_markers"][0])


class ChoosingAuditsTest(unittest.TestCase):
    def test_named_audits_run_alone_and_an_out_file_gets_the_lines_whole(self) -> None:
        out = session.root / "findings.txt"
        code, lines, _errors = run_script([str(session.modules[FAULTY]), "--audit", "work_markers", "--audit", "repeated_lines", "--out", str(out)], session.environ)
        self.assertEqual((code, lines), (0, []))
        written = out.read_text(encoding="utf-8").splitlines()
        self.assertEqual(sorted(by_audit(written)), ["repeated_lines", "work_markers"])

    def test_an_unknown_audit_or_module_exits_with_the_usage_code(self) -> None:
        self.assertEqual(run_script([str(session.modules[CLEAN]), "--audit", "spelling"], session.environ)[0], 2)
        self.assertEqual(run_script(["no-such-module"], session.environ)[0], 2)

    def test_the_option_turns_an_audit_off_and_a_name_runs_it_anyway(self) -> None:
        turned_off = {name: False for name in run_audits.AUDITS if name != "layout"}
        self.assertEqual(run_audits.audits_to_run([], turned_off), ["layout"])
        self.assertEqual(run_audits.audits_to_run(["tests"], turned_off), ["tests"])


class NoSessionTest(unittest.TestCase):
    def test_without_a_session_the_audits_that_need_the_profile_each_say_so_and_the_others_run(self) -> None:
        environ = {key: value for key, value in session.environ.items() if key != WIRED_FOLDER_VARIABLE}
        code, lines, _errors = run_script([str(session.modules[FAULTY]), "--audit", "name_clashes", "--audit", "references", "--audit", "validity"], environ)
        self.assertEqual(code, 0)
        found = by_audit(lines)
        for name in ("name_clashes", "validity"):
            self.assertEqual(len(found[name]), 1)
            self.assertIn("needs the session's profile", found[name][0])
        self.assertIn("were not checked", found["references"][-1])
        self.assertIn("docs/first.md#Missing has no such heading", "\n".join(found["references"]))


if __name__ == "__main__":
    unittest.main()
