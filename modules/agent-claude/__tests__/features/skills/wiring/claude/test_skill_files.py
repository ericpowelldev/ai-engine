"""Tests of the skill files of Claude: who may start a skill, its input and its keys for Claude, the rule file that points to it, and its measured loads."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Sequence

from baseline.__tests__.engine_test_helpers import files_under, wiring_file
from baseline.features.content.collect import SessionTexts, Skill
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.mark import has_mark
from baseline.features.wired_folder.writer import PART_BODY, PART_DESCRIPTION, Writer
from baseline.features.wiring.session_context import Handoffs
from baseline.features.wiring.wiring_load import PHASE_WRITE
from lib.forms.on_demand_pointers import ON_DEMAND_POINTERS, build_on_demand_pointers
from lib.forms.skill import TRIGGERED_BY_AGENT, TRIGGERED_BY_ANY, TRIGGERED_BY_ARCHITECT, TRIGGERED_BY_SKILLS

from .....wiring_test_kit import BRAND, MODULE_FOLDER, PROFILE_NAME, connector_context

# CONSTANTS ---------------------------------------------------------------- #

POINTERS_ON = build_on_demand_pointers(True, "Read {name} before this file.")
POINTERS_OFF = build_on_demand_pointers(False, "")
DESCRIPTION = 'Report "the difference": over or short.'
BODY = "Count the till.\n\nWrite the total in the book."

# HELPERS ---------------------------------------------------------------- #


def skill(name: str = "close-till", **fields: object) -> Skill:
    """Build a skill of the content-type `notes` that a module brings."""
    return Skill(name, "kitchen", DESCRIPTION, f"\n{BODY}\n", content_type="notes", **fields)


# CORE - SKILL FILES TESTS ---------------------------------------------------------------- #


class SkillFilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = wiring_file(MODULE_FOLDER, "skills", BRAND, "skill_files")

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.abspath(temp.name))
        self.wired = self.root / "wired"
        self.issues = Issues()
        self.writer = Writer(self.wired, brand=BRAND, profile=PROFILE_NAME)

    def write(self, *skills: Skill, pointers: Sequence[object] = (POINTERS_ON,)) -> None:
        """Run the write connector over the skills, with each of the given pointers handed by a module, then finish the writer."""
        handoffs = Handoffs()
        for value in pointers:
            handoffs.hand(ON_DEMAND_POINTERS, value, "loading")
        texts = SessionTexts({item.name: item for item in skills}, (), {})
        self.files.write_skills(connector_context(self.root, "write_skills", PHASE_WRITE, self.writer, self.issues, handoffs=handoffs, texts=texts))
        self.loads = [(load.path, load.module, load.content_type, load.part, load.size) for load in self.writer.measured_loads()]
        self.writer.finish(self.issues)

    def lines(self, path: str) -> list:
        """Give the lines of a written file, which carries the mark of the wiring."""
        text = (self.wired / path).read_text(encoding="utf-8")
        self.assertTrue(has_mark(text))
        return text.splitlines()

    def frontmatter(self, name: str = "close-till") -> list:
        """Give the lines of a written skill's frontmatter below the mark, which is its first line."""
        lines = self.lines(f"skills/{name}/SKILL.md")
        self.assertTrue(has_mark(lines[1]))
        return lines[2 : lines.index("---", 1)]

    def rule(self, name: str = "close-till") -> list:
        """Give the last line of a skill's rule file, its pointer line, after checking that the file lists the patterns."""
        lines = self.lines(f"rules/{name}.md")
        self.assertTrue(has_mark(lines[1]))
        self.assertEqual([lines[0], *lines[2:5]], ["---", "paths:", '  - "till/*.md"', "---"])
        return lines[-1]

    def test_a_skill_of_any_has_no_key_for_who_starts_it(self) -> None:
        self.write(skill(triggered_by=TRIGGERED_BY_ANY))
        self.assertEqual(self.issues.as_dicts(), [])
        self.assertEqual(self.frontmatter(), ['name: "close-till"', f"description: {json.dumps(DESCRIPTION)}"])
        self.assertEqual("\n".join(self.lines("skills/close-till/SKILL.md")[-3:]), BODY)

    def test_a_skill_of_the_architect_is_closed_to_the_agent(self) -> None:
        self.write(skill(triggered_by=TRIGGERED_BY_ARCHITECT))
        self.assertEqual(self.frontmatter()[2:], ["disable-model-invocation: true"])

    def test_a_skill_of_the_agent_is_hidden_from_the_architects_commands(self) -> None:
        self.write(skill(triggered_by=TRIGGERED_BY_AGENT))
        self.assertEqual(self.frontmatter()[1:], [f"description: {json.dumps(DESCRIPTION)}", "user-invocable: false"])

    def test_a_skill_of_skills_is_hidden_and_its_description_says_that_only_another_skill_opens_it(self) -> None:
        self.write(skill(triggered_by=TRIGGERED_BY_SKILLS))
        self.assertEqual(self.frontmatter()[1:], [f"description: {json.dumps(f'Only another skill opens this one. {DESCRIPTION}')}", "user-invocable: false"])

    def test_the_input_is_the_argument_hint_and_only_the_keys_for_claude_are_written_with_hyphens(self) -> None:
        self.write(skill(input="[day]", brand_keys={BRAND: {"model": "small", "allowed_tools": ["Read", "Bash(git:*)"]}, "other-brand": {"tools": "all"}}))
        self.assertEqual(self.frontmatter()[2:], ['argument-hint: "[day]"', 'allowed-tools: ["Read", "Bash(git:*)"]', 'model: "small"'])

    def test_a_key_for_claude_wins_over_the_wirings_own_and_a_boolean_is_written_in_lowercase(self) -> None:
        self.write(skill(triggered_by=TRIGGERED_BY_ARCHITECT, brand_keys={BRAND: {"disable_model_invocation": False, "background": True}}))
        self.assertEqual(self.frontmatter()[2:], ["disable-model-invocation: false", "background: true"])

    def test_a_skill_with_file_patterns_gets_a_rule_file_with_the_last_handed_line(self) -> None:
        self.write(skill(filetypes=("till/*.md",)), skill("open-till"), pointers=(POINTERS_OFF, POINTERS_ON))
        self.assertEqual(self.rule(), "Read close-till before this file.")
        self.assertFalse((self.wired / "rules" / "open-till.md").exists())

    def test_without_usable_pointers_no_rule_file_is_written(self) -> None:
        for pointers, count in (((), 0), (({"enabled": True, "line": ""},), 1)):
            with self.subTest(pointers=pointers):
                self.issues, self.writer = Issues(), Writer(self.wired, brand=BRAND, profile=PROFILE_NAME)
                self.write(skill(filetypes=("till/*.md",)), pointers=pointers)
                self.assertEqual(len(self.issues), count)
                self.assertEqual([path for path in files_under(self.wired) if path.startswith("rules/")], [])

    def test_no_rule_file_is_written_with_the_pointers_off(self) -> None:
        self.write(skill(filetypes=("till/*.md",)), pointers=(POINTERS_OFF,))
        self.assertEqual([path for path in files_under(self.wired) if path.startswith("rules/")], [])

    def test_no_rule_file_points_to_a_skill_that_the_agent_may_not_load_by_itself(self) -> None:
        closed = (TRIGGERED_BY_ARCHITECT, TRIGGERED_BY_SKILLS)
        self.write(*(skill(f"till-{who}", triggered_by=who, filetypes=("till/*.md",)) for who in (*closed, TRIGGERED_BY_AGENT)))
        self.assertEqual([path for path in files_under(self.wired) if path.startswith("rules/")], [f"rules/till-{TRIGGERED_BY_AGENT}.md"])

    def test_a_file_pattern_with_a_tab_or_a_line_break_is_an_issue_and_its_skill_is_left_out(self) -> None:
        unsafe = [skill(f"till-{place}", filetypes=("till/*.md", pattern)) for place, pattern in enumerate(("a\tb", "a\nb", "a\rb"))]
        self.write(skill(filetypes=("till/*.md",)), *unsafe)
        self.assertEqual([issue.source.split()[-1] for issue in self.issues], [f"notes/{item.name}" for item in unsafe])
        self.assertEqual([path for path in files_under(self.wired) if path.startswith(("rules/", "skills/"))], ["rules/close-till.md", "skills/close-till/SKILL.md"])

    def test_a_skill_is_measured_as_its_description_its_body_and_its_pointer_line(self) -> None:
        self.write(skill(filetypes=("till/*.md",)))
        self.assertEqual(
            self.loads,
            [
                ("rules/close-till.md", "kitchen", "notes", PART_DESCRIPTION, len("Read close-till before this file.")),
                ("skills/close-till/SKILL.md", "kitchen", "notes", PART_DESCRIPTION, len(DESCRIPTION)),
                ("skills/close-till/SKILL.md", "kitchen", "notes", PART_BODY, len(BODY)),
            ],
        )

    def test_only_the_load_of_a_body_states_the_kind_and_the_added_characters_of_its_skill(self) -> None:
        self.write(skill(filetypes=("till/*.md",), kind="opening", added_chars=7))
        stated = [(load.part, load.kind, load.added_chars) for load in self.writer.measured_loads()]
        self.assertEqual(stated, [(PART_DESCRIPTION, "", 0), (PART_DESCRIPTION, "", 0), (PART_BODY, "opening", 7)])


if __name__ == "__main__":
    unittest.main()
