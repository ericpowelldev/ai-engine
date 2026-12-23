"""Tests of the validator of the content-type `varieties`, run through the baseline's validator runner."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.features.content.validator import load_validator, run_validator

# CONSTANTS ---------------------------------------------------------------- #

FEATURE_FOLDER = Path(__file__).resolve().parents[3] / "features" / "varieties"
CONTENT_FOLDER = Path(__file__).resolve().parents[3] / "content" / "varieties"

# CORE - TESTS ---------------------------------------------------------------- #


class ValidateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        function, problem = load_validator(FEATURE_FOLDER / "validate.py")
        assert function is not None, problem
        cls.function = staticmethod(function)

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def run_on_text(self, text: str, limits: dict = None, file_name: str = "tomato.md"):
        """Write a document into the temporary folder and run the validator on it."""
        path = self.folder / file_name
        path.write_text(text, encoding="utf-8")
        return run_validator(self.function, path, limits or {})

    def test_a_variety_gives_one_entry_named_by_its_file_with_its_description_and_body(self) -> None:
        entries, problems = self.run_on_text("---\ndescription: Saving tomato seed.\n---\n\n# Tomato\n\nFerment the seed.\n")
        self.assertEqual(problems, [])
        self.assertEqual([entry["name"] for entry in entries], ["tomato"])
        self.assertEqual(entries[0]["fields"]["description"], "Saving tomato seed.")
        self.assertIn("Ferment the seed.", entries[0]["fields"]["body"])

    def test_each_variety_of_the_content_is_valid(self) -> None:
        documents = sorted(CONTENT_FOLDER.glob("*.md"))
        self.assertTrue(documents)
        for document in documents:
            with self.subTest(document=document.name):
                entries, problems = run_validator(self.function, document, {})
                self.assertEqual((len(entries), problems), (1, []))

    def test_a_document_with_a_problem_gives_no_entry_and_one_problem(self) -> None:
        cases = {
            "no frontmatter": "# Tomato\n\nFerment the seed.\n",
            "empty description": "---\ndescription: \"\"\n---\n\nFerment the seed.\n",
            "no body": "---\ndescription: Saving tomato seed.\n---\n",
        }
        for case, text in cases.items():
            with self.subTest(case=case):
                entries, problems = self.run_on_text(text)
                self.assertEqual((entries, len(problems)), ([], 1))

    def test_a_description_over_the_cap_description_chars_keeps_the_entry_with_one_warning(self) -> None:
        text = "---\ndescription: Saving tomato seed.\n---\n\nFerment the seed.\n"
        entries, problems = self.run_on_text(text, {"description_chars": 5})
        self.assertEqual((len(entries), len(problems)), (1, 1))
        entries, problems = self.run_on_text(text, {"description_chars": 500})
        self.assertEqual((len(entries), problems), (1, []))

    def test_a_cap_that_is_no_whole_number_keeps_the_entry_with_one_warning(self) -> None:
        text = "---\ndescription: Saving tomato seed.\n---\n\nFerment the seed.\n"
        for wrong in ("5", 5.5, True):
            entries, problems = self.run_on_text(text, {"description_chars": wrong})
            self.assertEqual((len(entries), len(problems)), (1, 1), wrong)

    def test_a_document_with_no_body_and_a_description_over_the_cap_reports_both(self) -> None:
        entries, problems = self.run_on_text("---\ndescription: Saving tomato seed.\n---\n", {"description_chars": 5})
        self.assertEqual((entries, len(problems)), ([], 2))

    def test_a_file_that_is_no_markdown_document_is_refused(self) -> None:
        entries, problems = self.run_on_text("{}", file_name="tomato.json")
        self.assertEqual((entries, len(problems)), ([], 1))


if __name__ == "__main__":
    unittest.main()
