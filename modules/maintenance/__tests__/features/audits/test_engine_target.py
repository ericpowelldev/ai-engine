"""Tests of the audits of the engine as a whole: they run on a clean and a faulty fixture engine, read no module, and run its tests only when asked."""

# IMPORTS ---------------------------------------------------------------- #

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Sequence, Tuple
from unittest import mock

from baseline.features.modules.module_code import import_module_file

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "audits"

runner = import_module_file(MODULE_FOLDER / "features" / "audits" / "runner.py")

# CONSTANTS ---------------------------------------------------------------- #

HOST = "fixture-host.local"

# The planted texts that name a person or a machine, put together here so that no file of the engine holds them whole.
HOME_FOLDER = "/".join(("", "Users", "someone", "notes"))
WINDOWS_FOLDER = "\\".join(("C:", "Users", "someone2", "notes"))
PLANTED_DOCUMENTS = {
    "docs/personal.md": [
        "Mail goes to " + "@".join(("someone", "planted-mail.net")) + ".",
        " ".join(("Author:", "Pat", "Example")),
        "Clone from " + "@".join(("https://planted-user:planted-secret", "code.example.net/project.git")),
        "See https://" + "/".join(("github.com", "planted-account", "project", "issues")) + " for the open ones.",
        "Write to " + "@".join(("someone", "example.org")) + " for the made-up shop.",
    ],
    "docs/paths.md": [f"The notes sit in {HOME_FOLDER} on one machine and in {WINDOWS_FOLDER} on another.", f"This runs on {HOST} only."],
    "docs/dashes.md": [f"One clause {chr(0x2014)} and another."],
    "docs/markers.md": [" ".join(("TO" "DO:", "finish the document."))],
    "docs/__fixtures__/dashes.md": [f"A fixture {chr(0x2014)} too."],
    "examples/bakery/README.md": ["The flour is in `shelf/flour.txt`."],
    "examples/bakery/shelf/flour.txt": ["Rye."],
    "modules/broken-module/dashes.md": [f"A module {chr(0x2014)} of its own."],
}

# The file and the line of each finding in the faulty engine, by audit. `code_form` has more, which a test of its own counts.
EXPECTED = {
    "brand_words": [("README.md", 3), ("docs/agent.md", 3), ("docs/tools.md", 3), ("docs/tools.md", 3)],
    "content_cuts": [("baseline/shelf.py", 14)],
    "dead_code": [("baseline/typed_names.py", 6), ("lib/places.py", 10), ("lib/twin_a.py", 6), ("lib/twin_b.py", 6), ("lib/untidy.py", 16)],
    "engine_words": [("docs/words.md", 3)],
    "exceptions": [("audit/exceptions.json", 0)],
    "file_name_literals": [("baseline/typed_names.py", 8)],
    "fixed_engine_root": [("baseline/shelf.py", 30)],
    "import_layers": [("lib/upward.py", 5)],
    "library_users": [*((f"lib/{name}.py", 0) for name in ("places", "twin_a", "twin_b", "untidy", "upward")), ("lib/untidy.py", 22)],
    "machine_paths": [("docs/paths.md", 1), ("docs/paths.md", 1), ("docs/paths.md", 2)],
    "markdown_fences": [("docs/fences.md", 7)],
    "module_names": [("baseline/oven.py", 13), ("baseline/oven.py", 16)],
    "named_parts": [("docs/parts.md", 3), ("docs/unread.md", 0)],
    "named_paths": [("docs/missing.md", 3)],
    "names_of_tests": [("lib/__tests__/test_kettle.py", 0), ("lib/__tests__/test_twins.py", 0)],
    "newer_python": [("baseline/oven.py", 22)],
    "older_forms": [("baseline/oven.py", 16)],
    "outside_places": [("lib/places.py", 12)],
    "passing_functions": [("baseline/shelf.py", 22)],
    "personal_data": [("docs/personal.md", line) for line in (1, 2, 3, 4)],
    "places_of_tests": [(name, 0) for name in ("__fixtures__", "__tests__", "baseline/__tests__", "docs/__fixtures__")],
    "python_commands": [("docs/commands.md", 3)],
    "readme_levels": [("README.md", 5)],
    "real_places": [("lib/__tests__/test_kettle.py", 13)],
    "repeated_functions": [("lib/twin_a.py", 6), ("lib/twin_b.py", 6)],
    "repeated_lines": [("docs/first.md", 3)],
    "restated_defaults": [("baseline/oven.py", 18), ("docs/words.md", 5)],
    "session_exits": [("baseline/oven.py", 17), ("lib/untidy.py", 23)],
    "swallowed_errors": [("baseline/oven.py", 14)],
    "typed_caps": [("baseline/shelf.py", 19)],
    "weak_tests": [("lib/__tests__/test_twins.py", 10)],
    "work_markers": [("docs/markers.md", 1)],
    "writing": [("docs/__fixtures__/dashes.md", 1), ("docs/dashes.md", 1)],
}

# HELPERS ---------------------------------------------------------------- #


def run_of(engine: Path, named: Sequence[str] = (), limits: Sequence[Path] = ()):
    """Run the audits of an engine, every one when none is named, in no session and on the made-up machine."""
    with mock.patch("socket.gethostname", return_value=HOST):
        run, problem = runner.run_audits(engine, named, {}, limits=[str(limit) for limit in limits])
    assert run is not None, problem
    return run


# CORE - TESTS ---------------------------------------------------------------- #


class EngineTargetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        engine = cls.engine = Path(os.path.realpath(temporary.name)) / "faulty-engine"
        shutil.copytree(FIXTURES / "faulty-engine", engine, ignore=shutil.ignore_patterns("__pycache__"))
        for relative, lines in PLANTED_DOCUMENTS.items():
            (engine / relative).parent.mkdir(parents=True, exist_ok=True)
            (engine / relative).write_text("\n".join(lines) + "\n", encoding="utf-8")
        cls.findings = run_of(engine).findings

    def test_the_clean_engine_has_no_finding_and_a_note_that_its_tests_did_not_run(self) -> None:
        run = run_of(FIXTURES / "clean-engine")
        self.assertEqual(run.findings, [])
        self.assertEqual(len(run.notes), 1)
        self.assertIn("the audit tests did not run", run.notes[0])

    def test_the_tests_of_the_engine_run_by_name_or_for_a_path(self) -> None:
        failing = self.engine / "lib" / "__tests__" / "test_twins.py"
        for named, limits, expected in ((("tests",), (), 1), ((), (failing,), 1), ((), (self.engine / "docs",), 0)):
            with self.subTest(named=named, limits=limits):
                run = run_of(self.engine, named, limits)
                self.assertEqual(([finding.path for finding in run.findings if finding.audit == "tests"], run.notes), (["lib/__tests__/test_twins.py"] * expected, []))

    def test_each_audit_finds_its_planted_faults_and_no_more(self) -> None:
        places: Dict[str, List[Tuple[str, int]]] = {}
        for finding in self.findings:
            places.setdefault(finding.audit, []).append((finding.path, finding.line))
        self.assertEqual(set(places), set(runner.audits_of(runner.AuditTarget(self.engine, "engine", is_engine=True))) - {"tests"} | {"exceptions"})
        places.pop("code_form")
        self.assertEqual({audit: sorted(found) for audit, found in places.items()}, {audit: sorted(found) for audit, found in EXPECTED.items()})

    def test_code_form_finds_each_fault_of_form(self) -> None:
        found = [(finding.path, finding.message) for finding in self.findings if finding.audit == "code_form"]
        self.assertEqual(
            [message for path, message in found if path == "lib/untidy.py"],
            [
                "the file does not open with a description",
                "the section IMPORTS is out of order",
                "a section separator is not in the standard form",
                "the function called has no docstring",
                "the docstring of never_called spans more than one line",
            ],
        )
        self.assertEqual([message for path, message in found if path == "lib/untidy.sh"], ["the file does not open with a description", "the file has no section separator"])

    def test_no_audit_reads_a_module(self) -> None:
        self.assertEqual([finding for finding in self.findings if finding.path.startswith("modules/")], [])

    def test_a_file_beside_the_modules_belongs_to_the_engine(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            engine = Path(temporary)
            for relative in ("modules/README.md", "modules/tidy-module/README.md", "modules/tidy-module/module.json"):
                (engine / relative).parent.mkdir(parents=True, exist_ok=True)
                (engine / relative).write_text("{}\n", encoding="utf-8")
            target = runner.AuditTarget(engine, "engine", is_engine=True)
            self.assertEqual(target.files(), [engine / "modules" / "README.md"])


if __name__ == "__main__":
    unittest.main()
