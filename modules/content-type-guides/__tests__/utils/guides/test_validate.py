"""Tests of the validator of a guide file and a guide folder."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.content.validator import load_validator, run_validator
from lib.documents.frontmatter import split_document

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "guides"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "guides"

# HELPERS ---------------------------------------------------------------- #


def run_on(path: Path, limits: Optional[dict] = None):
    """Run the real validator through the baseline's runner with the given limits, giving its entries and problems."""
    function, problem = load_validator(UTILS_FOLDER / "validate.py")
    assert function is not None, problem
    return run_validator(function, path, limits or {})


# CORE - TESTS ---------------------------------------------------------------- #


class ValidGuideTest(unittest.TestCase):
    def test_a_guide_file_is_one_entry_with_the_plain_case_for_each_missing_field(self) -> None:
        entries, problems = run_on(FIXTURES / "till-closing.md")
        self.assertEqual(problems, [])
        self.assertEqual([entry["name"] for entry in entries], ["till-closing"])
        self.assertEqual(
            entries[0]["fields"],
            {
                "description": "Close the till at the end of the day. Use when the shop shuts.",
                "input": "",
                "trigger": "auto",
                "wiring": {},
                "metadata": {},
                "filetypes": [],
                "body": "# Till closing\n\nCount the coins, then write the total on the sheet.",
                "folder": "",
                "background": [],
            },
        )

    def test_a_guide_folder_gives_one_entry_per_guide_with_the_background_of_the_folder(self) -> None:
        entries, problems = run_on(FIXTURES / "catering")
        self.assertEqual(problems, [])
        self.assertEqual([entry["name"] for entry in entries], ["catering-delivery", "catering-quote"])
        for entry in entries:
            self.assertEqual(entry["fields"]["folder"], "catering")
            self.assertEqual([item["file"] for item in entry["fields"]["background"]], ["README.md", "pricing-background.md"])
        self.assertTrue(entries[0]["fields"]["background"][1]["body"].startswith("# Pricing background"))

    def test_the_frontmatter_reads_a_quoted_text_a_dashed_list_a_nested_group_and_a_plain_text(self) -> None:
        entries, _problems = run_on(FIXTURES / "catering")
        fields = entries[1]["fields"]
        self.assertEqual(fields["description"], "Write a quote for a catering order: use when a customer asks for a price.")
        self.assertEqual(fields["input"], "the customer's order")
        self.assertEqual(fields["trigger"], "manual")
        self.assertEqual(fields["wiring"], {"agent_roles": ["main"], "agent_brands": [], "platforms": [], "brandx": {"allowed_tools": "Read, Write"}})
        self.assertEqual(fields["metadata"], {"date": "2026-03-02"})
        self.assertTrue(fields["body"].startswith("# Catering quote"))


class InvalidGuideTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def write(self, name: str, text: str) -> Path:
        """Write a file in the temporary folder, giving its path."""
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def guide_text(self, frontmatter: str) -> str:
        """Give the text of a guide file with the given frontmatter lines."""
        return f"---\n{frontmatter}\n---\n\nBody.\n"

    def problems_of(self, frontmatter: str):
        """Give the entries and problems of a guide file with the given frontmatter lines."""
        return run_on(self.write("one.md", self.guide_text(frontmatter)))

    def test_a_missing_or_empty_description_is_a_problem(self) -> None:
        for frontmatter in ("trigger: manual", "description:", 'description: ""'):
            entries, problems = self.problems_of(frontmatter)
            self.assertEqual(entries, [])
            self.assertEqual(problems, ["one.md: description must be a text with something in it"])

    def test_a_description_over_the_limit_description_chars_leaves_only_that_guide_out(self) -> None:
        folder = FIXTURES / "catering"
        entries, _problems = run_on(folder)
        shortest = min(len(entry["fields"]["description"]) for entry in entries)
        for limit, kept in ((shortest, 1), ("short", len(entries))):
            with self.subTest(limit=limit):
                within, problems = run_on(folder, {"description_chars": limit})
                self.assertEqual((len(within), len(problems)), (kept, len(entries) - kept))

    def test_a_trigger_outside_the_three_is_a_problem(self) -> None:
        _entries, problems = self.problems_of("description: Go.\ntrigger: sometimes")
        self.assertEqual(problems, ["one.md: trigger must be one of auto, by_name, manual"])

    def test_the_forms_of_wiring_metadata_and_input_are_checked(self) -> None:
        cases = {
            "wiring: main": "wiring must be a group",
            "wiring:\n  agent_roles: main": "wiring agent_roles must be a list of text",
            "wiring:\n  platforms: [1]": "wiring platforms must be a list of text",
            "wiring:\n  brandx: yes": "wiring brandx must be a group for one brand",
            "wiring:\n  Brand_X:\n    model: small": "wiring Brand_X is no brand's name: lowercase letters and digits joined by single hyphens",
            "metadata: soon": "metadata must be a group",
            "input: [1]": "input must be a text",
        }
        for extra, expected in cases.items():
            _entries, problems = self.problems_of("description: Go.\n" + extra)
            self.assertEqual(problems, [f"one.md: {expected}"], extra)

    def test_a_frontmatter_that_cannot_be_read_is_the_problem_the_reader_gives(self) -> None:
        for frontmatter in ("description: Go.\nbroken line", "description: Go.\ndescription: Again."):
            text = self.guide_text(frontmatter)
            entries, problems = run_on(self.write("one.md", text))
            self.assertEqual(entries, [])
            self.assertEqual(problems, [f"one.md: {split_document(text)[2]}"])

    def test_a_document_without_frontmatter_outside_a_guide_folder_is_a_problem(self) -> None:
        path = self.write("plain.md", "# Plain\n\nNo frontmatter.\n")
        self.assertEqual(run_on(path), ([], ["plain.md: a document without frontmatter belongs in a guide folder"]))

    def test_a_file_that_is_not_markdown_is_a_problem(self) -> None:
        path = self.write("notes.txt", "text")
        self.assertEqual(run_on(path), ([], ["notes.txt: a guide is a markdown document"]))

    def test_a_guide_folder_keeps_its_valid_guides_and_reports_the_rest(self) -> None:
        self.write("pack/good.md", "---\ndescription: Good.\n---\nBody.\n")
        self.write("pack/bad.md", "---\ntrigger: auto\n---\nBody.\n")
        self.write("pack/data.csv", "a,b")
        self.write("pack/inner/deep.md", "---\ndescription: Deep.\n---\nBody.\n")
        self.write("pack/.hidden.md", "---\ndescription: Hidden.\n---\n")
        entries, problems = run_on(self.folder / "pack")
        self.assertEqual([entry["name"] for entry in entries], ["good"])
        self.assertEqual(
            problems,
            [
                "bad.md: description must be a text with something in it",
                "data.csv: a guide folder holds markdown documents only, so it is left out",
                "inner: a guide folder holds markdown documents only, so it is left out",
            ],
        )

    def test_a_guide_folder_with_no_guide_is_a_problem(self) -> None:
        self.write("pack/README.md", "# Only background\n")
        self.assertEqual(run_on(self.folder / "pack"), ([], ["the guide folder holds no guide"]))


if __name__ == "__main__":
    unittest.main()
