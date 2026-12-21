"""Tests of the content of Claude loaded on demand: the skill of each piece, the rule file that points to it by its file patterns, the pointer line from the handed pointers or the default, and the pieces that are not written."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import MappingProxyType
from typing import Sequence

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.connectors.session_context import Handoffs
from baseline.connectors.wire_profile import Contributions
from baseline.connectors.wiring_load import PHASE_WRITE
from baseline.contributions.collect import OnDemandPiece
from baseline.issues.issues import Issues
from baseline.wired_folder.mark import has_mark
from baseline.wired_folder.writer import Writer
from lib.documents.frontmatter import split_document
from lib.forms.on_demand_pointers import ON_DEMAND_POINTERS, build_on_demand_pointers

from .wiring_test_kit import BRAND, MODULE_FOLDER, PROFILE_NAME, connector_context

# CONSTANTS ---------------------------------------------------------------- #

POINTER_LINE = "Read {name} before this file."

# HELPERS ---------------------------------------------------------------- #


def piece(name: str, filetypes: tuple = ("**/*.dough",), description: str = "Baking bread: proofing and shaping.") -> OnDemandPiece:
    """Build a piece of the content-type `notes` loaded on demand."""
    return OnDemandPiece(name, "notes", "kitchen", description, "Proof the dough twice.\n", filetypes)


# CORE - ON DEMAND FILES TESTS ---------------------------------------------------------------- #


class OnDemandFilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = wiring_file(MODULE_FOLDER, BRAND, "on_demand_files")

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.abspath(temp.name))
        self.wired = self.root / "wired"
        self.issues = Issues()
        self.writer = Writer(self.wired, brand=BRAND, profile=PROFILE_NAME)

    def write(self, *pieces: OnDemandPiece, pointers: Sequence[object] = (build_on_demand_pointers(True, POINTER_LINE),)) -> None:
        """Run the write connector over the pieces in a write-phase context, with each of the given pointers handed by a module, then finish the writer."""
        handoffs = Handoffs()
        for value in pointers:
            handoffs.hand(ON_DEMAND_POINTERS, value, "loading")
        contributions = Contributions(MappingProxyType({}), "", tuple(pieces), MappingProxyType({}))
        self.files.write_on_demand(connector_context(self.root, "write_on_demand", PHASE_WRITE, self.writer, self.issues, handoffs=handoffs, contributions=contributions))
        self.writer.finish(self.issues)

    def read(self, path: str):
        """Read a written file into its frontmatter and its body."""
        text = (self.wired / path).read_text(encoding="utf-8")
        self.assertTrue(has_mark(text))
        group, body, problem = split_document(text)
        self.assertIsNone(problem)
        return group, body

    def read_rule(self, path: str):
        """Read a written rule file into its file patterns, each a quoted item of the list `paths`, and its pointer line."""
        text = (self.wired / path).read_text(encoding="utf-8")
        self.assertTrue(has_mark(text))
        lines = text.splitlines()
        self.assertEqual((lines[0], lines[1]), (self.files.FRONTMATTER_FENCE, "paths:"))
        end = lines.index(self.files.FRONTMATTER_FENCE, 1)
        patterns = [json.loads(line.strip()[2:]) for line in lines[2:end]]
        self.assertTrue(all(line.startswith("  - ") for line in lines[2:end]))
        return patterns, lines[-1]

    def written_paths(self) -> list:
        """List the files written under the skills and rules folders."""
        return sorted(path.relative_to(self.wired).as_posix() for path in self.wired.rglob("*.md"))

    def skill_paths(self, *names: str) -> list:
        """List the skill paths of the named pieces, sorted."""
        return sorted(self.files.SKILL_PATH.format(name=name) for name in names)

    def test_a_piece_gets_its_skill_and_a_rule_file_with_its_patterns_and_the_handed_line(self) -> None:
        description = 'Baking: "proofing", shaping.'
        self.write(piece("bread", ("**/*.dough", "recipes/*.md"), description))
        self.assertEqual(self.issues.as_dicts(), [])
        group, body = self.read(self.files.SKILL_PATH.format(name="bread"))
        self.assertEqual(group, {"name": "bread", "description": description})
        self.assertTrue(body.endswith("Proof the dough twice."))
        patterns, pointer = self.read_rule(self.files.RULE_PATH.format(name="bread"))
        self.assertEqual(patterns, ["**/*.dough", "recipes/*.md"])
        self.assertEqual(pointer, POINTER_LINE.replace(self.files.POINTER_NAME_MARKER, "bread"))

    def test_a_pieces_input_and_its_keys_for_claude_reach_its_skill(self) -> None:
        keys = {"claude": {"allowed_tools": "Read", "model": "small"}, "other-brand": {"effort": "low"}}
        self.write(replace(piece("bread"), input="the dough", brand_keys=keys))
        group, _body = self.read(self.files.SKILL_PATH.format(name="bread"))
        self.assertEqual(
            group,
            {"name": "bread", "description": piece("bread").description, "argument-hint": "the dough", "allowed-tools": "Read", "model": "small"},
        )

    def test_with_no_pointers_handed_the_rule_file_holds_the_default_line(self) -> None:
        self.write(piece("bread"), pointers=())
        self.assertEqual(self.issues.as_dicts(), [])
        _patterns, pointer = self.read_rule(self.files.RULE_PATH.format(name="bread"))
        self.assertEqual(pointer, self.files.DEFAULT_POINTER_LINE.replace(self.files.POINTER_NAME_MARKER, "bread"))

    def test_pointers_handed_off_write_the_skills_without_rule_files(self) -> None:
        self.write(piece("bread"), piece("rolls"), pointers=(build_on_demand_pointers(False, ""),))
        self.assertEqual(self.issues.as_dicts(), [])
        self.assertEqual(self.written_paths(), self.skill_paths("bread", "rolls"))

    def test_the_last_handed_pointers_win(self) -> None:
        self.write(piece("bread"), pointers=(build_on_demand_pointers(False, ""), build_on_demand_pointers(True, POINTER_LINE)))
        _patterns, pointer = self.read_rule(self.files.RULE_PATH.format(name="bread"))
        self.assertEqual(pointer, POINTER_LINE.replace(self.files.POINTER_NAME_MARKER, "bread"))

    def test_pointers_out_of_their_form_are_one_issue_each_and_leave_the_default_line(self) -> None:
        self.write(piece("bread"), pointers=({"enabled": True, "line": ""}, "off"))
        self.assertEqual(len(self.issues), 2)
        _patterns, pointer = self.read_rule(self.files.RULE_PATH.format(name="bread"))
        self.assertEqual(pointer, self.files.DEFAULT_POINTER_LINE.replace(self.files.POINTER_NAME_MARKER, "bread"))

    def test_a_piece_without_patterns_gets_only_its_skill(self) -> None:
        self.write(piece("bread", ()))
        self.assertEqual(self.issues.as_dicts(), [])
        self.assertEqual(self.written_paths(), self.skill_paths("bread"))

    def test_a_bad_pattern_and_a_repeated_name_are_issues_and_not_written(self) -> None:
        self.write(piece("bread"), piece("rolls", ("a\tb",)), piece("bread", ("*.cake",)))
        self.assertEqual(len(self.issues), 2)
        self.assertEqual(self.written_paths(), sorted([self.files.SKILL_PATH.format(name="bread"), self.files.RULE_PATH.format(name="bread")]))
        patterns, _pointer = self.read_rule(self.files.RULE_PATH.format(name="bread"))
        self.assertEqual(patterns, ["**/*.dough"])


if __name__ == "__main__":
    unittest.main()
