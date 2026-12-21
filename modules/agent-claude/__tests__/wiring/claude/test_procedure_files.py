"""Tests of the procedures of Claude: each procedure's file by who may start it, its input and its keys for Claude, and the content step that fills procedure names."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import MappingProxyType
from typing import Optional

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.connectors.wire_profile import Contributions
from baseline.connectors.wiring_load import PHASE_WRITE
from baseline.content.steps import TextFacts
from baseline.contributions.procedures import Procedure, read_handed_procedure
from baseline.issues.issues import Issues
from baseline.wired_folder.mark import has_mark
from baseline.wired_folder.writer import Writer
from lib.documents.frontmatter import split_document
from lib.forms.procedure import STARTED_BY_ARCHITECT

from .wiring_test_kit import BRAND, MODULE_FOLDER, PROFILE_NAME, connector_context

# HELPERS ---------------------------------------------------------------- #


def procedure(name: str, started_by: Optional[str], description: str = "Close the till at the end of the day.", body: str = "Count the till.") -> Procedure:
    """Build a procedure brought by a module of the profile."""
    return Procedure(name, "kitchen", description, started_by, body)


# CORE - PROCEDURE FILES TESTS ---------------------------------------------------------------- #


class ProcedureFilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = wiring_file(MODULE_FOLDER, BRAND, "procedure_files")

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.abspath(temp.name))
        self.wired = self.root / "wired"
        self.issues = Issues()
        self.writer = Writer(self.wired, brand=BRAND, profile=PROFILE_NAME)

    def write(self, *procedures: Procedure) -> None:
        """Run the write connector over the procedures in a write-phase context, then finish the writer."""
        contributions = Contributions(MappingProxyType({item.name: item for item in procedures}), "", (), MappingProxyType({}))
        self.files.write_procedures(connector_context(self.root, "write_procedures", PHASE_WRITE, self.writer, self.issues, contributions=contributions))
        self.loads = self.writer.measured_loads()
        self.writer.finish(self.issues)
        self.assertEqual(self.issues.as_dicts(), [])

    def read(self, path: str):
        """Read a written file into its frontmatter and its body."""
        text = (self.wired / path).read_text(encoding="utf-8")
        self.assertTrue(has_mark(text))
        group, body, problem = split_document(text)
        self.assertIsNone(problem)
        return group, body

    def test_a_handed_procedure_whose_name_holds_a_colon_is_refused_by_the_form(self) -> None:
        issues = Issues()
        handed = {"name": "order:README", "description": "D", "body": "B"}
        self.assertIsNone(read_handed_procedure("kitchen", handed, issues))
        self.assertEqual(len(issues), 1)

    def test_who_may_start_a_procedure_decides_its_file_and_its_frontmatter(self) -> None:
        self.write(procedure("close-till", None), procedure("open-till", STARTED_BY_ARCHITECT))
        anyone, anyone_body = self.read(self.files.SKILL_PATH.format(name="close-till"))
        self.assertEqual(anyone, {self.files.NAME_KEY: "close-till", self.files.DESCRIPTION_KEY: "Close the till at the end of the day."})
        self.assertTrue(anyone_body.endswith("Count the till."))
        user, _body = self.read(self.files.COMMAND_PATH.format(name="open-till"))
        self.assertNotIn(self.files.NAME_KEY, user)
        self.assertEqual(user[self.files.USER_ONLY_KEY], json.dumps(True))
        self.assertFalse((self.wired / self.files.SKILL_PATH.format(name="open-till")).exists())

    def test_a_description_with_quotes_and_colons_reads_back_whole(self) -> None:
        description = 'Report "the difference": over or short, and why.'
        self.write(procedure("close-till", None, description=description))
        group, _body = self.read(self.files.SKILL_PATH.format(name="close-till"))
        self.assertEqual(group[self.files.DESCRIPTION_KEY], description)

    def test_the_input_is_the_argument_hint_and_only_the_keys_for_claude_are_written_with_hyphens(self) -> None:
        brand_keys = {BRAND: {"model": "small", "allowed_tools": ["Read", "Bash(git:*)"]}, "other-brand": {"tools": "all"}}
        self.write(Procedure("close-till", "kitchen", "Close the till.", None, "Count the till.", "[day]", brand_keys))
        group, _body = self.read(self.files.SKILL_PATH.format(name="close-till"))
        self.assertEqual(group[self.files.INPUT_KEY], "[day]")
        self.assertEqual(group["allowed-tools"], ["Read", "Bash(git:*)"])
        self.assertEqual(group["model"], "small")
        self.assertNotIn("tools", group)
        self.assertEqual(list(group)[-2:], ["allowed-tools", "model"])

    def test_the_fill_step_writes_each_procedure_name_as_its_slash_name(self) -> None:
        facts = TextFacts("always-on text", "", "always_on", "always_on")
        text = "Run {{PROCEDURE:close-till}}, then {{PROCEDURE:open-till}}. Keep {{OTHER:x}} and {{PROCEDURE:}}."
        filled = self.files.fill_procedure_names(text, facts, self.issues)
        slash = self.files.SLASH_NAME
        expected = f"Run {slash.format(name='close-till')}, then {slash.format(name='open-till')}. Keep {{{{OTHER:x}}}} and {{{{PROCEDURE:}}}}."
        self.assertEqual(filled, expected)


if __name__ == "__main__":
    unittest.main()
