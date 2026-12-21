"""Tests of the scripted audits: the script `audits` run in-process in a temporary session, on a module with nothing wrong and on a module with a fault for each audit, with the audits chosen by name or by the option, and without a session."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import shutil
import unittest
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, module_text_of
from baseline.creating.module import TEMPLATE_PARTS
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from lib.audits.file_name_literals import NAMES_FILE_LABEL
from lib.files.python_file import load_python_file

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
NAMES_FILE = Path(NAMES_FILE_LABEL)

# A line of a document of the faulty module, written again in a document of the session's engine.
ENGINE_DOCUMENT_LINE = "The brandx agent keeps the oven schedule of the bakery."

# The planted texts that name a person or a machine, put together here so that no file of the engine holds them whole. The test writes them into its copy of the faulty module.
HOME_FOLDER = "/".join(("", "Users", "someone", "notes"))
MAIL_ADDRESS = "@".join(("someone", "planted-mail.net"))
PLANTED_DOCUMENTS = {
    "docs/personal.md": ["# Personal data", f"Mail goes to {MAIL_ADDRESS}."],
    "docs/paths.md": ["# Paths", f"The notes sit in {HOME_FOLDER} on one machine."],
    "docs/dashes.md": ["# Dashes", f"One clause {chr(0x2014)} and another."],
}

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
    session = make_audit_session([HANDLER, CLEAN])
    names_file = session.root / "engine" / NAMES_FILE
    names_file.parent.mkdir(parents=True)
    shutil.copy(ENGINE_SOURCE_ROOT / NAMES_FILE, names_file)
    shutil.copytree(ENGINE_SOURCE_ROOT.joinpath(*TEMPLATE_PARTS), session.root / "engine" / Path(*TEMPLATE_PARTS))
    (session.root / "engine" / "docs").mkdir()
    (session.root / "engine" / "docs" / "bakery.md").write_text(ENGINE_DOCUMENT_LINE + "\n", encoding="utf-8")
    for relative, lines in PLANTED_DOCUMENTS.items():
        (session.modules[FAULTY] / relative).write_text("\n".join(lines) + "\n", encoding="utf-8")
    code, faulty_lines, errors = run_script([str(session.modules[FAULTY])], session.environ)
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
        for expected in ("MAINTENANCE.md: the module has no MAINTENANCE.md", "scratch: a module has no such", "module.json: a module has no field type", "wiring/stray.md", "utils/run.py: utils/ holds only topic folders", "utils/topic: the topic has scripts", "utils/topic/__fixtures__: __fixtures__ belongs at the module's root", "audit/items.json: audit item 2", "README.md: the module has a docs/ folder and the document lacks the line"):
            self.assertIn(expected, text)
        self.assertEqual(len(self.found["layout"]), 9)

    def test_layout_finds_each_heading_of_the_template_that_a_maintenance_document_lacks(self) -> None:
        folder = session.root / "partial-module"
        folder.mkdir()
        (folder / "MAINTENANCE.md").write_text("# Maintaining\n\n## Tests\n\nNone.\n", encoding="utf-8")
        found = run_audits.layout.document_findings(folder, session.root / "engine")
        self.assertEqual(len(found), 3)
        self.assertTrue(all(finding.path == "MAINTENANCE.md" and "lacks the heading" in finding.message for finding in found))
        self.assertNotIn("## Tests", "\n".join(finding.message for finding in found))

    def test_layout_says_when_the_template_cannot_be_read(self) -> None:
        found = run_audits.layout.document_findings(session.modules[CLEAN], session.root / "no-engine")
        self.assertEqual([finding.message.startswith("the module template cannot be read") for finding in found], [True])

    def test_brand_words_reads_the_brand_from_the_wiring_folder_and_finds_it_in_the_readme_and_the_docs(self) -> None:
        text = "\n".join(self.found["brand_words"])
        for expected in (f"README.md:3: the word {BRAND} names a brand", f"docs/agent.md:3: the word {BRAND} names a brand"):
            self.assertIn(expected, text)
        self.assertEqual(len(self.found["brand_words"]), 2)

    def test_name_clashes_names_the_other_module_that_defines_the_entry(self) -> None:
        self.assertEqual(self.found["name_clashes"], [f"name_clashes: the notes entry Proofing is also defined by {module_text_of(session.modules[HANDLER])}"])

    def test_the_options_table_differs_from_the_declared_defaults(self) -> None:
        self.assertEqual(len(self.found["options_table"]), 1)

    def test_references_finds_each_link_and_placeholder_that_names_nothing(self) -> None:
        text = "\n".join(self.found["references"])
        for expected in ("procedure nowhere", "docs/first.md#Missing has no such heading", "../outside.md leads outside", "script absent", "env SECRET_KEY is a secret", "env NOT_SET is not an env", "the see Nowhere"):
            self.assertIn(expected, text)
        self.assertEqual(len(self.found["references"]), 7)

    def test_repeated_lines_finds_the_line_of_both_documents_and_the_line_that_a_document_of_the_engine_repeats(self) -> None:
        self.assertEqual(len(self.found["repeated_lines"]), 2)
        shared = [line for line in self.found["repeated_lines"] if "docs/first.md:3" in line]
        self.assertEqual(len(shared), 1)
        self.assertIn("docs/second.md:3", shared[0])
        [across] = [line for line in self.found["repeated_lines"] if "docs/agent.md:3" in line]
        self.assertIn("engine:docs/bakery.md:1", across)

    def test_named_paths_finds_the_path_that_exists_nowhere_and_not_the_one_that_exists(self) -> None:
        self.assertEqual(len(self.found["named_paths"]), 1)
        self.assertIn("docs/missing.md:3", self.found["named_paths"][0])
        self.assertIn("docs/nowhere.md", self.found["named_paths"][0])

    def test_unused_options_finds_the_option_that_no_code_names(self) -> None:
        self.assertEqual(len(self.found["unused_options"]), 1)
        self.assertIn("unused_options: module.json: ", self.found["unused_options"][0])
        self.assertIn("loaves", self.found["unused_options"][0])

    def test_tests_finds_the_failing_file_and_the_one_over_the_time_limit(self) -> None:
        text = "\n".join(self.found["tests"])
        self.assertIn("test_failing.py: ", text)
        self.assertNotIn("test_failing.py: ran over", text)
        self.assertIn(f"test_hanging.py: ran over its time limit of {TEST_TIMEOUT_SECONDS} seconds", text)

    def test_validity_reports_the_wiring_issue_of_the_module_that_the_profile_does_not_load(self) -> None:
        self.assertTrue(self.found["validity"])
        self.assertTrue(all(FAULTY in line for line in self.found["validity"]))
        self.assertIn("notes.txt", "\n".join(self.found["validity"]))

    def test_code_form_finds_the_script_with_no_section_separator(self) -> None:
        self.assertIn("code_form: utils/topic/script.py:1: the file has no section separator", self.found["code_form"])

    def test_dead_code_finds_the_function_that_no_line_of_the_engine_or_the_module_names(self) -> None:
        self.assertIn("dead_code: utils/topic/script.py:4: no other line names the function weigh", self.found["dead_code"])

    def test_repeated_functions_finds_both_twins(self) -> None:
        self.assertEqual(
            self.found["repeated_functions"],
            [
                "repeated_functions: utils/checked/twin.py:4: the function twice_the_gains has the same body as utils/topic/twin.py:4",
                "repeated_functions: utils/topic/twin.py:4: the function double_positive has the same body as utils/checked/twin.py:4",
            ],
        )

    def test_module_imports_finds_the_import_and_the_loader_path_that_name_another_module(self) -> None:
        self.assertEqual(
            self.found["module_imports"],
            [
                "module_imports: utils/topic/reach.py:5: the file imports from the modules package",
                "module_imports: utils/topic/reach.py:12: the file loads code with a path that names another module",
            ],
        )

    def test_outside_places_finds_the_line_that_asks_for_the_home_folder(self) -> None:
        self.assertEqual(self.found["outside_places"], ["outside_places: utils/topic/reach.py:13: the line reaches the home folder or a shell startup file"])

    def test_file_name_literals_finds_the_typed_module_file_name(self) -> None:
        self.assertEqual(len(self.found["file_name_literals"]), 1)
        self.assertIn("utils/topic/reach.py:13", self.found["file_name_literals"][0])

    def test_machine_paths_finds_the_home_folder(self) -> None:
        self.assertEqual(self.found["machine_paths"], ["machine_paths: docs/paths.md:2: the path of a home or user folder"])

    def test_markdown_fences_finds_only_the_indented_fence(self) -> None:
        self.assertEqual(self.found["markdown_fences"], ["markdown_fences: docs/fences.md:7: a code fence opens after indentation"])

    def test_personal_data_finds_the_address_of_mail(self) -> None:
        self.assertEqual(self.found["personal_data"], ["personal_data: docs/personal.md:2: an address of mail"])

    def test_python_commands_finds_the_bare_command(self) -> None:
        self.assertEqual(len(self.found["python_commands"]), 1)
        self.assertIn("docs/commands.md:3", self.found["python_commands"][0])

    def test_wiring_tests_finds_the_wiring_folder_with_no_test(self) -> None:
        self.assertEqual(self.found["wiring_tests"], ["wiring_tests: wiring/brandx: the wiring for the brand brandx has no test"])

    def test_writing_finds_the_em_dash(self) -> None:
        self.assertEqual(self.found["writing"], ["writing: docs/dashes.md:2: an em-dash"])

    def test_work_markers_finds_the_marker(self) -> None:
        self.assertEqual(len(self.found["work_markers"]), 1)
        self.assertIn("README.md:3", self.found["work_markers"][0])


class UtilPlaceholderTest(unittest.TestCase):
    def test_references_takes_a_util_that_names_a_file_of_utils(self) -> None:
        self.assertEqual(run_audits.references.util_problem("topic/script.py", session.modules[CLEAN]), "")

    def test_references_reports_a_util_that_names_no_file_of_utils(self) -> None:
        problem = run_audits.references.util_problem("topic/missing.py", session.modules[CLEAN])
        self.assertTrue(problem)
        self.assertIn("topic/missing.py", problem)

    def test_references_reports_a_util_that_leads_outside_utils(self) -> None:
        problem = run_audits.references.util_problem("../module.json", session.modules[CLEAN])
        self.assertTrue(problem)
        self.assertIn("../module.json", problem)
        self.assertNotEqual(problem, run_audits.references.util_problem("missing.py", session.modules[CLEAN]))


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
