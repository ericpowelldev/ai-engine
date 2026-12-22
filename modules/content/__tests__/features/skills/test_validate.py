"""Tests of the validator of a skill folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.content.validator import load_validator, run_validator
from lib.documents.frontmatter import split_document

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
VALIDATOR = MODULE_FOLDER / "features" / "skills" / "validate.py"
PLAIN_TEXT = "---\ndescription: Close the till.\n---\n\nCount the coins.\n"

# CORE - TESTS ---------------------------------------------------------------- #


class ValidateSkillTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.skill = Path(temporary.name) / "till-closing"
        self.write("README.md", PLAIN_TEXT)

    def write(self, name: str, text: str) -> None:
        """Write a file in the skill's folder."""
        path = self.skill / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_on(self, path: Path, limits=None):
        """Run the real validator through the baseline's runner, giving its entries and problems."""
        function, problem = load_validator(VALIDATOR)
        assert function is not None, problem
        return run_validator(function, path, limits or {})

    def problems_of(self, frontmatter: str):
        """Give the entries and the problems of the skill with the given frontmatter lines."""
        self.write("README.md", f"---\n{frontmatter}\n---\n\nBody.\n")
        return self.run_on(self.skill)

    def test_a_skill_is_one_entry_with_the_plain_case_for_each_missing_field(self) -> None:
        self.write("sheet.md", "# Sheet\n")
        self.write("scripts/count.py", "")
        entries, problems = self.run_on(self.skill)
        self.assertEqual(problems, [])
        fields = {"description": "Close the till.", "triggered_by": "any", "input": "", "filetypes": [], "wiring": {}, "body": "Count the coins.", "documents": {"sheet": "# Sheet"}}
        self.assertEqual([(entry["name"], {**entry["fields"], "body": entry["fields"]["body"].strip(), "documents": {name: text.strip() for name, text in entry["fields"]["documents"].items()}}) for entry in entries], [("till-closing", fields)])

    def test_an_item_that_is_no_folder_with_a_readme_is_a_problem(self) -> None:
        self.write("inner/deep.md", PLAIN_TEXT)
        for path in (self.skill / "README.md", self.skill / "inner"):
            entries, problems = self.run_on(path)
            self.assertEqual((entries, len(problems)), ([], 1), path.name)

    def test_a_wrong_field_of_the_frontmatter_leaves_the_skill_out(self) -> None:
        cases = {
            "input: the day": "description must be a text with something in it",
            'description: ""': "description must be a text with something in it",
            "description: Go.\ntriggered_by: sometimes": "triggered_by must be one of any, agent, architect, skills",
            "description: Go.\ninput: [1]": "input must be a text",
            "description: Go.\nfiletypes: till": "filetypes must be a list of text",
            "description: Go.\nwiring: main": "wiring must be a group",
            "description: Go.\nwiring:\n  agent_roles: main": "wiring agent_roles must be a list of text",
            "description: Go.\nwiring:\n  brandx: yes": "wiring brandx must be a group for one brand",
        }
        for frontmatter, expected in cases.items():
            self.assertEqual(self.problems_of(frontmatter), ([], [f"README.md: {expected}"]), frontmatter)

    def test_a_problem_of_the_metadata_keeps_the_skill_and_the_metadata_never_reaches_the_entry(self) -> None:
        dated = "description: Go.\nmetadata:\n  date_created: 2026-01-02\n  date_modified: 2026-01-02"
        for frontmatter, count in ((dated, 0), (dated + "\n  origin: x", 1)):
            with self.subTest(frontmatter=frontmatter):
                entries, problems = self.problems_of(frontmatter)
                self.assertEqual((len(entries), len(problems)), (1, count))
                self.assertNotIn("metadata", entries[0]["fields"])

    def test_a_frontmatter_that_cannot_be_read_is_the_problem_the_reader_gives(self) -> None:
        text = "---\ndescription: Go.\ndescription: Again.\n---\n\nBody.\n"
        self.write("README.md", text)
        self.assertEqual(self.run_on(self.skill), ([], [f"README.md: {split_document(text)[2]}"]))

    def test_a_description_over_the_cap_keeps_the_skill_and_a_limit_that_is_no_number_is_none(self) -> None:
        entries, problems = self.run_on(self.skill, {"description_chars": 5})
        self.assertEqual((len(entries), len(problems)), (1, 1))
        self.assertIn("description", problems[0])
        self.assertEqual(self.run_on(self.skill, {"description_chars": "short"})[1], [])

    def test_a_file_out_of_the_form_is_left_out_alone(self) -> None:
        self.write("prices.csv", "a,b")
        self.write("second.md", PLAIN_TEXT)
        self.write(".hidden.md", PLAIN_TEXT)
        entries, problems = self.run_on(self.skill)
        self.assertEqual(entries[0]["fields"]["documents"], {})
        self.assertEqual([problem.split(":")[0] for problem in problems], ["prices.csv", "second.md"])


if __name__ == "__main__":
    unittest.main()
