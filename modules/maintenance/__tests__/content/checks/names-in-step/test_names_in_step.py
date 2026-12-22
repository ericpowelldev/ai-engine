"""Tests of the check `names-in-step`, run in this process in a temporary session: the first run records the names, a removed name still named elsewhere is a finding, and outside a session the check passes."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import shutil
import unittest
from pathlib import Path
from typing import Tuple

from baseline.__tests__.engine_test_helpers import write_text
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import LOAD_ORDER_FILE_NAME
from lib.names.names import path_key

MODULE_FOLDER = Path(__file__).resolve().parents[4]
CONTENT_MODULE = MODULE_FOLDER.parent / "content"
FLOWS_MODULE = MODULE_FOLDER.parent / "flows"

audit_session_case = import_module_file(MODULE_FOLDER / "__tests__" / "features" / "audits" / "audit_session_case.py")
check = import_module_file(MODULE_FOLDER / "content" / "checks" / "names-in-step" / "scripts" / "check.py")

# CORE - TESTS ---------------------------------------------------------------- #


class NamesInStepTest(unittest.TestCase):
    def setUp(self) -> None:
        self.session = audit_session_case.make_audit_session(["notes-handler", "clean-module"])
        self.addCleanup(self.session.temporary.cleanup)
        self.handler = self.session.modules["notes-handler"]

    def run_check(self, written: Path, without_session: bool = False) -> Tuple[int, str]:
        """Run the check for a write of the file, giving its exit code and its errors."""
        environ = {**self.session.environ, check.FILE_VARIABLE: str(written)}
        if without_session:
            environ.pop(WIRED_FOLDER_VARIABLE)
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = check.main(environ)
        return code, errors.getvalue()

    def test_a_removed_skill_that_another_module_names_is_a_finding_after_the_first_run(self) -> None:
        skill = self.handler / "content" / "skills" / "knead"
        written = self.handler / "content" / "notes" / "shop.json"
        self.assertEqual(self.run_check(written), (0, ""))
        shutil.rmtree(skill)
        code, errors = self.run_check(written)
        self.assertEqual(code, check.FINDING_CODE)
        self.assertEqual(errors.splitlines()[1:], [f"knead: {path_key(self.session.modules['clean-module'])}: content/skills/bake/README.md:6: skill"])
        self.assertEqual(self.run_check(written), (0, ""))

    def test_a_removed_shared_document_is_a_finding_where_no_document_of_its_own_answers(self) -> None:
        other = self.session.modules["clean-module"]
        for module in (self.handler, other):
            document = module / "content" / "skills" / "~shared" / "voice.md"
            document.parent.mkdir(parents=True, exist_ok=True)
            document.write_text("Speak plainly.\n", encoding="utf-8")
        for skill in (self.handler / "content" / "skills" / "knead", other / "content" / "skills" / "bake"):
            with (skill / "README.md").open("a", encoding="utf-8") as readme:
                readme.write("\nRead {{FILE:~shared/voice.md}}.\n")
        written = self.handler / "content" / "notes" / "shop.json"
        self.assertEqual(self.run_check(written), (0, ""))
        (self.handler / "content" / "skills" / "~shared" / "voice.md").unlink()
        code, errors = self.run_check(written)
        self.assertEqual(code, check.FINDING_CODE)
        found = errors.splitlines()[1:]
        self.assertEqual(len(found), 1, errors)
        self.assertIn(f": {path_key(self.handler)}: content/skills/knead/README.md:", found[0])

    def test_a_module_that_the_profile_does_not_load_is_followed(self) -> None:
        self.session = audit_session_case.make_audit_session(["clean-module"])
        self.addCleanup(self.session.temporary.cleanup)
        handler = self.session.modules["notes-handler"]
        written = handler / "content" / "notes" / "shop.json"
        self.assertEqual(self.run_check(written), (0, ""))
        shutil.rmtree(handler / "content" / "skills" / "knead")
        code, errors = self.run_check(written)
        self.assertEqual(code, check.FINDING_CODE)
        self.assertIn("knead: ", errors)

    def test_switching_a_feature_off_removes_no_name(self) -> None:
        skill = self.handler / "content" / "skills" / "knead" / "README.md"
        skill.write_text(skill.read_text(encoding="utf-8").replace("---\n", "---\nfeature: notes\n", 1), encoding="utf-8")
        written = self.handler / "content" / "notes" / "shop.json"
        self.assertEqual(self.run_check(written), (0, ""))
        load_order = self.session.root / "profiles" / audit_session_case.PROFILE_NAME / LOAD_ORDER_FILE_NAME
        audit_session_case.switch_feature_off(load_order, self.handler, "notes")
        self.assertEqual(self.run_check(written), (0, ""))

    def test_a_removed_skill_of_a_flow_is_a_finding(self) -> None:
        self.session = audit_session_case.make_audit_session(["notes-handler", "clean-module"], others=[FLOWS_MODULE])
        self.addCleanup(self.session.temporary.cleanup)
        handler = self.session.modules["notes-handler"]
        flow = handler / "content" / "flows" / "swap"
        for relative in ("README.md", "skills/set/README.md"):
            write_text(flow / relative, "---\ndescription: Set out the tables.\n---\n\nSet them out.\n")
        with (self.session.modules["clean-module"] / "content" / "skills" / "bake" / "README.md").open("a", encoding="utf-8") as readme:
            readme.write("\nThen {{SKILL:swap-set}}.\n")
        written = flow / "README.md"
        self.assertEqual(self.run_check(written), (0, ""))
        shutil.rmtree(flow / "skills" / "set")
        code, errors = self.run_check(written)
        self.assertEqual(code, check.FINDING_CODE, errors)
        self.assertIn("swap-set: ", errors)

    def test_an_activity_that_a_later_module_brings_is_not_removed(self) -> None:
        self.session = audit_session_case.make_audit_session(["notes-handler", "clean-module"], others=[CONTENT_MODULE])
        self.addCleanup(self.session.temporary.cleanup)
        handler, other = self.session.modules["notes-handler"], self.session.modules["clean-module"]
        activity = '{"name": "sowing", "load_when": "Load when sowing.", "rules": [{"name": "%s", "statement": "Sow."}]}'
        written = handler / "content" / "activities" / "sowing.json"
        write_text(written, activity % "sowing-space")
        with (other / "content" / "skills" / "bake" / "README.md").open("a", encoding="utf-8") as readme:
            readme.write("\nThen {{SKILL:activity-sowing}}.\n")
        self.assertEqual(self.run_check(written), (0, ""))
        write_text(other / "content" / "activities" / "sowing.json", activity % "sowing-water")
        self.assertEqual(self.run_check(written), (0, ""))

    def test_a_file_outside_content_or_outside_a_session_passes_and_records_nothing(self) -> None:
        self.assertEqual(self.run_check(self.handler / "module.json"), (0, ""))
        self.assertEqual(self.run_check(self.handler / "content" / "notes" / "shop.json", without_session=True), (0, ""))
        self.assertEqual(list(self.session.root.rglob(f"{check.RECORD_FOLDER_NAME}/*")), [])


if __name__ == "__main__":
    unittest.main()
