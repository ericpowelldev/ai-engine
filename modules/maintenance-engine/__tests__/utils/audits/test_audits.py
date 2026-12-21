"""Tests of the scripted audits of the engine outside `modules/`: every audit finds its planted fault in a faulty engine and nothing in a clean one, the run's limits, the left-out modules, the session's engine root, and the refusals of the script."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import List, Set, Tuple

from baseline.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE
from lib.audits.findings import Finding
from lib.audits.machine_paths import host_values
from lib.files.python_file import load_python_file

MODULE_FOLDER = Path(__file__).resolve().parents[3]
AUDITS_FOLDER = MODULE_FOLDER / "utils" / "audits"

run_engine_audits = load_python_file(AUDITS_FOLDER / "run_engine_audits.py", once=True)
engine_context = load_python_file(AUDITS_FOLDER / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext

# CONSTANTS ---------------------------------------------------------------- #

FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "audits"
CLEAN_ENGINE = FIXTURES / "clean-engine"
FAULTY_ENGINE = FIXTURES / "faulty-engine"
HOST = "fixture-host.local"
EM_DASH = chr(0x2014)

# The planted texts that name a person or a machine, put together here so that no file of the engine holds them whole.
HOME_FOLDER = "/".join(("", "Users", "someone", "notes"))
WINDOWS_FOLDER = "\\".join(("C:", "Users", "someone2", "notes"))
MAIL_ADDRESS = "@".join(("someone", "planted-mail.net"))
RESERVED_ADDRESS = "@".join(("someone", "example.org"))
PLANTED_DOCUMENTS = {
    "docs/personal.md": [
        "# Personal data",
        f"Mail goes to {MAIL_ADDRESS}.",
        " ".join(("Author:", "Pat", "Example")),
        "Clone from " + "@".join(("https://planted-user:planted-secret", "code.example.net/project.git")),
        "See https://" + "/".join(("github.com", "planted-account", "project", "issues")) + " for the open ones.",
        f"Write to {RESERVED_ADDRESS} for the made-up shop.",
    ],
    "docs/paths.md": [
        "# Paths",
        f"The notes sit in {HOME_FOLDER} on one machine and in {WINDOWS_FOLDER} on another.",
        f"This runs on {HOST} only.",
    ],
    "docs/dashes.md": ["# Dashes", f"One clause {EM_DASH} and another."],
}

# HELPERS ---------------------------------------------------------------- #


def write_lines(path: Path, lines: List[str]) -> None:
    """Write lines as a text file, creating the folders above it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def context_of(root: Path, limits: Tuple[Path, ...] = ()) -> EngineContext:
    """Give the context of a run on a root, with the planted host as the machine's value."""
    return EngineContext(root, limits, tuple(host_values(HOST)))


def places(findings: List[Finding], audit: str) -> Set[Tuple[str, int]]:
    """Give the file and line of each finding of one audit."""
    return {(finding.path, finding.line) for finding in findings if finding.audit == audit}


def messages(findings: List[Finding], audit: str, path: str) -> List[str]:
    """Give the messages of one audit's findings in one file, in order."""
    return [finding.message for finding in findings if finding.audit == audit and finding.path == path]


def run_main(argv: List[str], environ: dict) -> Tuple[int, str, str]:
    """Run the script's main in this process, giving its exit code, standard output, and standard error."""
    out, error = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
        code = run_engine_audits.main(argv, environ)
    return code, out.getvalue(), error.getvalue()


# CORE - TESTS ---------------------------------------------------------------- #


class EngineAuditsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory()
        cls.faulty = Path(os.path.realpath(cls.temporary.name)) / "faulty-engine"
        shutil.copytree(FAULTY_ENGINE, cls.faulty)
        for relative, lines in PLANTED_DOCUMENTS.items():
            write_lines(cls.faulty / relative, lines)
        cls.findings = run_engine_audits.collect_findings(context_of(cls.faulty))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    # The Clean And The Faulty Engine //

    def test_the_clean_engine_has_no_finding(self) -> None:
        self.assertEqual(run_engine_audits.collect_findings(context_of(CLEAN_ENGINE)), [])

    def test_every_audit_finds_something_in_the_faulty_engine_and_none_fails(self) -> None:
        self.assertEqual({finding.audit for finding in self.findings}, set(run_engine_audits.AUDITS))
        self.assertFalse([finding for finding in self.findings if "the audit failed" in finding.message])

    def test_brand_words_finds_the_brand_in_a_neutral_part_and_the_docs_and_not_in_its_wiring(self) -> None:
        self.assertEqual(places(self.findings, "brand_words"), {("README.md", 3), ("docs/agent.md", 3)})
        self.assertIn("brandx", messages(self.findings, "brand_words", "README.md")[0])

    def test_code_form_finds_each_fault_of_form(self) -> None:
        python = messages(self.findings, "code_form", "lib/untidy.py")
        self.assertEqual(
            python,
            [
                "the file does not open with a description",
                "the section IMPORTS is out of order",
                "a section separator is not in the standard form",
                "the function called has no docstring",
                "the docstring of never_called spans more than one line",
            ],
        )
        shell = messages(self.findings, "code_form", "lib/untidy.sh")
        self.assertEqual(shell, ["the file does not open with a description", "the file has no section separator"])

    def test_dead_code_finds_only_the_function_that_nothing_names(self) -> None:
        self.assertEqual(messages(self.findings, "dead_code", "lib/untidy.py"), ["no other line names the function never_called"])

    def test_repeated_functions_finds_both_twins_and_none_other(self) -> None:
        self.assertEqual(places(self.findings, "repeated_functions"), {("lib/twin_a.py", 6), ("lib/twin_b.py", 6)})
        self.assertEqual(messages(self.findings, "repeated_functions", "lib/twin_a.py"), ["the function double_positive has the same body as lib/twin_b.py:6"])

    def test_named_paths_finds_the_path_that_exists_nowhere_and_not_the_one_that_exists(self) -> None:
        self.assertEqual(places(self.findings, "named_paths"), {("docs/missing.md", 3)})
        self.assertIn("docs/nowhere.md", messages(self.findings, "named_paths", "docs/missing.md")[0])

    def test_repeated_lines_finds_the_line_of_both_documents_at_the_first(self) -> None:
        self.assertEqual(places(self.findings, "repeated_lines"), {("docs/first.md", 3)})
        self.assertIn("docs/second.md:3", messages(self.findings, "repeated_lines", "docs/first.md")[0])

    def test_outside_places_finds_the_line_that_asks_for_the_home_folder(self) -> None:
        self.assertEqual(places(self.findings, "outside_places"), {("lib/places.py", 12)})

    def test_file_name_literals_finds_the_typed_name_and_not_the_names_file(self) -> None:
        self.assertEqual(places(self.findings, "file_name_literals"), {("lib/typed_names.py", 8)})

    def test_machine_paths_finds_both_home_folders_and_the_host(self) -> None:
        found = messages(self.findings, "machine_paths", "docs/paths.md")
        self.assertEqual(found.count("the path of a home or user folder"), 2)
        self.assertEqual(len(found), 3)

    def test_markdown_fences_finds_only_the_indented_fence(self) -> None:
        self.assertEqual(places(self.findings, "markdown_fences"), {("docs/fences.md", 7)})

    def test_personal_data_finds_each_kind(self) -> None:
        found = places(self.findings, "personal_data")
        self.assertEqual({line for _path, line in found}, {2, 3, 4, 5})

    def test_python_commands_finds_the_bare_command(self) -> None:
        self.assertEqual(places(self.findings, "python_commands"), {("docs/commands.md", 3)})

    def test_writing_finds_the_em_dash(self) -> None:
        self.assertEqual(places(self.findings, "writing"), {("docs/dashes.md", 2)})

    def test_no_audit_judges_a_module(self) -> None:
        self.assertFalse([finding for finding in self.findings if finding.path.startswith("modules/")])
        self.assertFalse({"module_form", "generated_documents", "wiring_tests"} & set(run_engine_audits.AUDITS))

    # Limits And Left-Out Modules //

    def test_a_limit_keeps_the_findings_to_its_file(self) -> None:
        limit = self.faulty / "docs" / "commands.md"
        found = run_engine_audits.collect_findings(context_of(self.faulty, (limit,)))
        self.assertEqual({finding.path for finding in found}, {"docs/commands.md"})

    def test_the_files_of_modules_are_never_read_by_an_audit_that_reads_files(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(os.path.realpath(folder))
            write_lines(root / "modules" / "topic" / "kept.md", [EM_DASH])
            write_lines(root / "lib" / "__fixtures__" / "kept.md", [EM_DASH])
            found = run_engine_audits.collect_findings(context_of(root), ["writing"])
        self.assertEqual([finding.path for finding in found], ["lib/__fixtures__/kept.md"])

    def test_brand_words_reads_the_neutral_parts_of_the_engine_and_leaves_out_every_module(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(os.path.realpath(folder))
            write_lines(root / "modules" / "topic" / "wiring" / "brandx" / "connectors.py", ["pass"])
            for kept in ("kept.md", "wiring/README.md", "__tests__/utils/kept.md", "__fixtures__/utils/kept.md", "wiring/brandx/skipped.md", "__tests__/wiring/brandx/skipped.md", "__fixtures__/wiring/brandx/skipped.md"):
                write_lines(root / "modules" / "topic" / kept, ["The brandx agent."])
            for kept in ("lib/kept.md", "lib/__tests__/kept.md", "__tests__/kept.md", "docs/kept.md", "examples/.profile/kept.md"):
                write_lines(root / kept, ["The brandx agent."])
            found = run_engine_audits.collect_findings(context_of(root), ["brand_words"])
        self.assertEqual(
            sorted(finding.path for finding in found),
            [
                "__tests__/kept.md",
                "docs/kept.md",
                "examples/.profile/kept.md",
                "lib/__tests__/kept.md",
                "lib/kept.md",
            ],
        )

    def test_brand_words_finds_a_product_word_that_a_brands_agent_module_lists(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(os.path.realpath(folder))
            write_lines(root / "modules" / "agent-brandx" / "wiring" / "brandx" / "product-words.json", ['{"words": ["gadget"]}'])
            write_lines(root / "modules" / "agent-brandx" / "wiring" / "brandx" / "README.md", ["A gadget."])
            write_lines(root / "docs" / "kept.md", ["Each Gadget works."])
            write_lines(root / "lib" / "__tests__" / "skipped.md", ["Each gadget works."])
            found = run_engine_audits.collect_findings(context_of(root), ["brand_words"])
        self.assertEqual([(finding.path, finding.line, finding.message) for finding in found], [("docs/kept.md", 1, "names the product word gadget of the brand brandx")])

    # The Script //

    def test_the_script_audits_the_session_engine_root_when_no_root_is_given(self) -> None:
        code, out, _error = run_main(["--audit", "writing"], {ENGINE_ROOT_VARIABLE: str(self.faulty)})
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "writing: docs/dashes.md:2: an em-dash")

    def test_the_script_prints_nothing_for_a_clean_engine(self) -> None:
        self.assertEqual(run_main(["--root", str(CLEAN_ENGINE), "--audit", "writing", "--audit", "code_form"], {}), (0, "", ""))

    def test_the_script_refuses_an_unknown_audit_a_root_that_is_no_folder_and_a_missing_path(self) -> None:
        for argv in (
            ["--root", str(self.faulty), "--audit", "no_such_audit"],
            ["--root", str(self.faulty / "version.json")],
            ["--root", str(self.faulty), "--path", str(self.faulty / "missing.md")],
        ):
            code, out, error = run_main(argv, {})
            self.assertEqual(code, USAGE_EXIT_CODE, argv)
            self.assertEqual(out, "")
            self.assertTrue(error)


if __name__ == "__main__":
    unittest.main()
