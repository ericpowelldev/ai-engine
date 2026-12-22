"""Tests of the validator of the content-type `glossary`, run through the baseline's validator runner."""

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path

from baseline.features.content.validator import load_validator, run_validator

# CONSTANTS ---------------------------------------------------------------- #

CODE_FOLDER = Path(__file__).resolve().parents[3] / "features" / "glossary"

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

    def run_on_text(self, text: str, file_name: str = "terms.json"):
        """Write a document into the temporary folder and run the validator on it."""
        path = self.folder / file_name
        path.write_text(text, encoding="utf-8")
        return run_validator(self.function, path, {})

    def run_on_terms(self, terms: list):
        """Run the validator on a document with the given terms."""
        return self.run_on_text(json.dumps({"terms": terms}))

    def test_a_term_gives_an_entry_named_by_the_term_with_each_missing_field_empty(self) -> None:
        entries, problems = self.run_on_terms([{"term": "packet", "meaning": "One envelope of seeds."}])
        self.assertEqual(problems, [])
        self.assertEqual(entries, [{"name": "packet", "fields": {"also": [], "meaning": "One envelope of seeds.", "wiring": {}}}])

    def test_a_problem_of_the_metadata_keeps_the_term_and_the_metadata_never_reaches_the_entry(self) -> None:
        dates = {"date_created": "2026-01-02", "date_modified": "2026-01-02"}
        for metadata, count in ((dates, 0), ({**dates, "origin": "x"}, 1)):
            with self.subTest(metadata=metadata):
                entries, problems = self.run_on_terms([{"term": "packet", "meaning": "One envelope.", "metadata": metadata}])
                self.assertEqual((len(entries), len(problems)), (1, count))
                self.assertNotIn("metadata", entries[0]["fields"])

    def test_a_term_with_a_problem_is_left_out_and_the_others_stay(self) -> None:
        bad_terms = [
            {"term": "", "meaning": "No term."},
            {"term": "bare"},
            {"term": "forms", "meaning": "Bad forms.", "also": "form"},
            {"term": "routed", "meaning": "Bad routing.", "wiring": {"agent_roles": "main"}},
            {"term": "branded", "meaning": "Bad brand group.", "wiring": {"some-brand": 5}},
            "not an object",
        ]
        entries, problems = self.run_on_terms([{"term": "packet", "meaning": "One envelope."}, *bad_terms])
        self.assertEqual([entry["name"] for entry in entries], ["packet"])
        self.assertEqual(len(problems), len(bad_terms))

    def test_a_meaning_over_the_cap_meaning_chars_keeps_the_term_with_one_warning(self) -> None:
        terms = [{"term": "packet", "meaning": "Short."}, {"term": "swap day", "meaning": "A longer meaning."}]
        path = self.folder / "terms.json"
        path.write_text(json.dumps({"terms": terms}), encoding="utf-8")
        for limit, count in ((len("Short."), 1), (True, 0)):
            with self.subTest(limit=limit):
                entries, problems = run_validator(self.function, path, {"meaning_chars": limit})
                self.assertEqual(([entry["name"] for entry in entries], len(problems)), (["packet", "swap day"], count))

    def test_a_term_with_a_fault_of_form_and_a_cap_is_left_out_and_reports_both(self) -> None:
        path = self.folder / "terms.json"
        path.write_text(json.dumps({"terms": [{"term": "packet", "meaning": "A meaning.", "also": "no list"}]}), encoding="utf-8")
        entries, problems = run_validator(self.function, path, {"meaning_chars": 3})
        self.assertEqual((entries, len(problems)), ([], 2))

    def test_a_term_used_twice_keeps_its_first_entry(self) -> None:
        entries, problems = self.run_on_terms([{"term": "packet", "meaning": "First."}, {"term": "packet", "meaning": "Second."}])
        self.assertEqual([entry["fields"]["meaning"] for entry in entries], ["First."])
        self.assertEqual(len(problems), 1)

    def test_a_document_that_cannot_be_read_as_a_glossary_gives_no_entry_and_one_problem(self) -> None:
        for case, text, file_name in (("not JSON", "{", "terms.json"), ("no terms list", '{"terms": {}}', "terms.json"), ("not a JSON file", "{}", "terms.md")):
            with self.subTest(case=case):
                entries, problems = self.run_on_text(text, file_name)
                self.assertEqual((entries, len(problems)), ([], 1))


if __name__ == "__main__":
    unittest.main()
