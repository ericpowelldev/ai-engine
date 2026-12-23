"""Tests of the check `fast-audits`, run in this process in a temporary session: a written file with problems, one without, and one in no module."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import unittest
from pathlib import Path
from typing import Tuple

from baseline.__tests__.engine_test_helpers import write_json, write_text
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import MODULE_FILE_NAME

MODULE_FOLDER = Path(__file__).resolve().parents[4]

audit_session_case = import_module_file(MODULE_FOLDER / "__tests__" / "features" / "audits" / "audit_session_case.py")
check = import_module_file(MODULE_FOLDER / "content" / "checks" / "fast-audits" / "scripts" / "check.py")

# CORE - TESTS ---------------------------------------------------------------- #


class FastAuditsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.session = audit_session_case.make_audit_session(["notes-handler", "clean-module"])
        cls.addClassCleanup(cls.session.temporary.cleanup)

    def run_check(self, written: Path) -> Tuple[int, str]:
        """Run the check for a write of the file, giving its exit code and its errors."""
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = check.main({**self.session.environ, check.FILE_VARIABLE: str(written)})
        return code, errors.getvalue()

    def test_a_written_file_with_problems_is_a_finding_with_only_its_own_lines(self) -> None:
        code, errors = self.run_check(self.session.modules["faulty-module"] / "README.md")
        self.assertEqual(code, check.FINDING_CODE)
        lines = errors.splitlines()[1:]
        self.assertEqual(sorted(line.split(": ", 1)[0] for line in lines), ["brand_words", "work_markers"])
        self.assertTrue(all("README.md:3" in line for line in lines))

    def test_a_placeholder_that_names_nothing_is_a_finding(self) -> None:
        code, errors = self.run_check(self.session.modules["faulty-module"] / "content" / "skills" / "study" / "README.md")
        self.assertEqual(code, check.FINDING_CODE)
        self.assertEqual({line.split(": ", 1)[0] for line in errors.splitlines()[1:]}, {"references"})

    def test_a_written_file_of_code_is_judged_by_the_audits_of_code(self) -> None:
        code, errors = self.run_check(self.session.modules["faulty-module"] / "features" / "weights" / "bake.py")
        self.assertEqual(code, check.FINDING_CODE)
        expected = {"import_layers", "loads_by_path", "module_names", "restated_defaults", "session_exits", "swallowed_errors"}
        self.assertEqual({line.split(": ", 1)[0] for line in errors.splitlines()[1:]}, expected)

    def test_every_quick_audit_judges_a_module(self) -> None:
        module = check.target.resolve_target(self.session.modules["clean-module"])[0]
        self.assertLessEqual(set(check.FAST_AUDITS), set(check.runner.audits_of(module)))

    def test_a_written_file_without_problems_passes(self) -> None:
        self.assertEqual(self.run_check(self.session.modules["clean-module"] / "content" / "skills" / "bake" / "README.md"), (0, ""))

    def test_the_engines_words_are_not_asked_of_the_content_of_a_module_outside_the_engine(self) -> None:
        content, document = "content/instructions/jars.md", "docs/jars.md"
        for place, judged, checked in (("engine/modules", [content, document], True), ("own", [document], False)):
            module = self.session.root / place / "jars"
            write_json(module / MODULE_FILE_NAME, {"name": "jars"})
            for path in (content, document):
                write_text(module / path, "# Jars\n\nAsk the user for a lid.\n")
            with self.subTest(place=place):
                run, _problem = check.runner.run_audits(str(module), ["engine_words"], self.session.environ)
                self.assertEqual(sorted(finding.path for finding in run.findings), judged)
                self.assertEqual(self.run_check(module / document)[0] == check.FINDING_CODE, checked)

    def test_a_file_in_no_module_passes(self) -> None:
        self.assertEqual(self.run_check(self.session.root / "home" / "letter.md"), (0, ""))


if __name__ == "__main__":
    unittest.main()
