"""Tests of the validator of the content-type `instructions`, run through the baseline's validator runner."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.features.content.validator import load_validator, run_validator

# CONSTANTS ---------------------------------------------------------------- #

CODE_FOLDER = Path(__file__).resolve().parents[3] / "features" / "instructions"

# CORE - TESTS ---------------------------------------------------------------- #


class ValidateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        function, problem = load_validator(CODE_FOLDER / "validate.py")
        assert function is not None, problem
        cls.function = staticmethod(function)

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def run_on_text(self, text: str, file_name: str = "opening.md", limits: Optional[dict] = None):
        """Write a document into the temporary folder and run the validator on it, with the limits when given."""
        path = self.folder / file_name
        path.write_text(text, encoding="utf-8")
        return run_validator(self.function, path, limits or {})

    def test_a_body_over_the_cap_body_chars_keeps_the_entry_with_one_warning(self) -> None:
        text = "---\ndescription: Opens a session.\n---\n\nText.\n"
        body_length = len("Text.")
        for limit, count in ((body_length - 1, 1), (body_length, 0), ("short", 0)):
            with self.subTest(limit=limit):
                entries, problems = self.run_on_text(text, limits={"body_chars": limit})
                self.assertEqual((len(entries), len(problems)), (1, count))

    def test_a_document_with_a_fault_of_form_and_a_body_over_its_cap_reports_both(self) -> None:
        entries, problems = self.run_on_text("---\ntitle: Opening\n---\n\nText.\n", limits={"body_chars": 1})
        self.assertEqual((entries, len(problems)), ([], 2))

    def test_a_document_gives_one_entry_named_by_its_file_with_its_description_and_body(self) -> None:
        entries, problems = self.run_on_text("---\ndescription: Opens a session.\n---\n\n# Title\n\nText.\n")
        self.assertEqual(problems, [])
        self.assertEqual(entries, [{"name": "opening", "fields": {"description": "Opens a session.", "body": "# Title\n\nText."}}])

    def test_a_document_that_is_not_whole_gives_no_entry_and_its_problems(self) -> None:
        cases = {
            "no frontmatter": "# Title\n\nText.\n",
            "no description": "---\ntitle: Opening\n---\n\nText.\n",
            "an empty body": "---\ndescription: Opens a session.\n---\n\n",
            "an unclosed frontmatter": "---\ndescription: Opens a session.\n\nText.\n",
        }
        for case, text in cases.items():
            with self.subTest(case=case):
                entries, problems = self.run_on_text(text)
                self.assertEqual(entries, [])
                self.assertEqual(len(problems), 1)

    def test_an_item_that_is_no_markdown_document_gives_a_problem(self) -> None:
        (self.folder / "notes.md").mkdir()
        (self.folder / "opening.txt").write_text("---\ndescription: Opens a session.\n---\n\nText.\n", encoding="utf-8")
        for path in (self.folder / "notes.md", self.folder / "opening.txt"):
            with self.subTest(item=path.name):
                entries, problems = run_validator(self.function, path, {})
                self.assertEqual((entries, len(problems)), ([], 1))


if __name__ == "__main__":
    unittest.main()
