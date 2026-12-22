"""Tests of the audits of the engine as a whole: the shared audits run on a clean and a faulty fixture engine, and read no module."""

# IMPORTS ---------------------------------------------------------------- #

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Tuple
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
    "modules/broken-module/dashes.md": [f"A module {chr(0x2014)} of its own."],
}

# The file and the line of each finding in the faulty engine, by audit. `code_form` has more, which a test of its own counts.
EXPECTED = {
    "brand_words": [("README.md", 3), ("docs/agent.md", 3)],
    "dead_code": [("lib/places.py", 10), ("lib/twin_a.py", 6), ("lib/twin_b.py", 6), ("lib/typed_names.py", 6), ("lib/untidy.py", 16)],
    "file_name_literals": [("lib/typed_names.py", 8)],
    "machine_paths": [("docs/paths.md", 1), ("docs/paths.md", 1), ("docs/paths.md", 2)],
    "markdown_fences": [("docs/fences.md", 7)],
    "named_paths": [("docs/missing.md", 3)],
    "outside_places": [("lib/places.py", 12)],
    "personal_data": [("docs/personal.md", line) for line in (1, 2, 3, 4)],
    "python_commands": [("docs/commands.md", 3)],
    "repeated_functions": [("lib/twin_a.py", 6), ("lib/twin_b.py", 6)],
    "repeated_lines": [("docs/first.md", 3)],
    "work_markers": [("docs/markers.md", 1)],
    "writing": [("docs/__fixtures__/dashes.md", 1), ("docs/dashes.md", 1)],
}

# HELPERS ---------------------------------------------------------------- #


def findings_of(engine: Path) -> list:
    """Run every audit of an engine, in no session and on the made-up machine."""
    with mock.patch("socket.gethostname", return_value=HOST):
        findings, problem = runner.find_findings(engine, (), {})
    assert findings is not None, problem
    return findings


# CORE - TESTS ---------------------------------------------------------------- #


class EngineTargetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        engine = Path(os.path.realpath(temporary.name)) / "faulty-engine"
        shutil.copytree(FIXTURES / "faulty-engine", engine)
        for relative, lines in PLANTED_DOCUMENTS.items():
            (engine / relative).parent.mkdir(parents=True, exist_ok=True)
            (engine / relative).write_text("\n".join(lines) + "\n", encoding="utf-8")
        cls.findings = findings_of(engine)

    def test_the_clean_engine_has_no_finding(self) -> None:
        self.assertEqual(findings_of(FIXTURES / "clean-engine"), [])

    def test_each_audit_finds_its_planted_faults_and_no_more(self) -> None:
        places: Dict[str, List[Tuple[str, int]]] = {}
        for finding in self.findings:
            places.setdefault(finding.audit, []).append((finding.path, finding.line))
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


if __name__ == "__main__":
    unittest.main()
