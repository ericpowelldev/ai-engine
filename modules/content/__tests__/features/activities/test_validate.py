"""Tests of the validator of an activity document."""

# IMPORTS ---------------------------------------------------------------- #

import json
import tempfile
import unittest
from pathlib import Path

from baseline.features.content.validator import load_validator, run_validator

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
CODE_FOLDER = MODULE_FOLDER / "features" / "activities"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "activities" / "documents"

# HELPERS ---------------------------------------------------------------- #


def run_on(path: Path, limits: dict = None):
    """Run the real validator through the baseline's runner, giving its entries and problems."""
    function, problem = load_validator(CODE_FOLDER / "validate.py")
    assert function is not None, problem
    return run_validator(function, path, limits or {})


# CORE - TESTS ---------------------------------------------------------------- #


class ValidActivityTest(unittest.TestCase):
    def test_each_rule_and_gotcha_is_one_entry_with_its_kind_and_activity(self) -> None:
        entries, problems = run_on(FIXTURES / "baking.json")
        self.assertEqual(problems, [])
        self.assertEqual([entry["name"] for entry in entries], ["baking-oven-preheat", "baking-scale-drifts"])
        rule, gotcha = (entry["fields"] for entry in entries)
        self.assertEqual((rule["kind"], gotcha["kind"]), ("rule", "gotcha"))
        self.assertEqual(rule["activity"], {"name": "baking", "load_when": "Load when mixing, proofing, or baking dough.", "filetypes": ["recipes/**/*.md"], "always_on": False})
        self.assertEqual(rule["statement"], "Preheat the oven fully before the first tray goes in.")
        self.assertEqual(rule["wiring"], {"agent_roles": ["main"], "platforms": ["mac"]})
        self.assertEqual(gotcha["do"], "Zero the scale before every batch.")
        self.assertNotIn("name", rule)

    def test_global_entries_get_no_brand(self) -> None:
        entries, problems = run_on(FIXTURES / "global.json")
        self.assertEqual(problems, [])
        self.assertTrue(entries[0]["fields"]["activity"]["always_on"])
        self.assertNotIn("wiring", entries[0]["fields"])

    def test_an_always_on_activity_named_after_a_brand_goes_to_that_brand_only(self) -> None:
        entries, problems = run_on(FIXTURES / "brandx.json")
        self.assertEqual(problems, [])
        self.assertEqual(entries[0]["fields"]["wiring"], {"agent_roles": ["main"], "agent_brands": ["brandx"]})


class InvalidActivityTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.folder = Path(self._temporary.name)

    def write(self, document, name: str = "act.json") -> Path:
        """Write a document as the file of an activity, giving its path."""
        path = self.folder / name
        path.write_text(document if isinstance(document, str) else json.dumps(document), encoding="utf-8")
        return path

    def problems_of(self, document, limits: dict = None):
        """Give the entries and problems of a document named `act`."""
        if isinstance(document, dict):
            document = {"name": "act", "load_when": "Load when acting.", **document}
        return run_on(self.write(document), limits)

    def test_a_missing_file_and_bad_json_are_problems(self) -> None:
        self.assertEqual(run_on(self.folder / "absent.json")[0], [])
        entries, problems = run_on(self.write("{ not json"))
        self.assertEqual(entries, [])
        self.assertEqual(len(problems), 1)

    def test_a_name_that_differs_from_the_file_leaves_the_activity_out(self) -> None:
        entries, problems = run_on(FIXTURES / "mismatch.json")
        self.assertEqual(entries, [])
        self.assertIn("differs", problems[0])

    def test_a_document_without_a_name_or_that_is_not_an_object_is_a_problem(self) -> None:
        self.assertEqual(len(run_on(self.write([1]))[1]), 1)
        self.assertEqual(len(run_on(self.write({"load_when": "x"}))[1]), 1)

    def test_load_when_is_required_unless_the_activity_is_always_on(self) -> None:
        self.assertEqual(len(run_on(self.write({"name": "act", "rules": []}))[1]), 1)
        self.assertEqual(run_on(self.write({"name": "act", "always_on": True, "rules": []}))[1], [])

    def test_fields_of_the_wrong_form_are_problems(self) -> None:
        for extra in ({"always_on": "yes"}, {"filetypes": "x"}, {"filetypes": [1]}, {"rules": {}}, {"gotchas": "x"}, {"load_when": 5}):
            with self.subTest(extra=extra):
                self.assertEqual(len(self.problems_of(extra)[1]), 1)

    def test_a_filetypes_pattern_with_a_brace_or_a_leading_current_folder_is_a_problem_that_says_the_form_to_use(self) -> None:
        for pattern, form in (("src/*.{ts,tsx}", "list each alternative as a pattern of its own"), ("a}b", "list each alternative as a pattern of its own"), ("./src/*.py", "write it relative to the project folder, without ./")):
            with self.subTest(pattern=pattern):
                entries, problems = self.problems_of({"filetypes": ["ok/*.md", pattern]})
                self.assertEqual(entries, [])
                self.assertEqual(len(problems), 1)
                self.assertIn(pattern, problems[0])
                self.assertIn(form, problems[0])

    def test_a_plain_pattern_and_a_dot_inside_a_pattern_are_valid(self) -> None:
        self.assertEqual(self.problems_of({"filetypes": ["src/**/*.py", "docs/./x.md"], "rules": [{"name": "r", "statement": "s"}]})[1], [])

    def test_an_invalid_entry_is_left_out_and_the_rest_stay(self) -> None:
        entries, problems = run_on(FIXTURES / "mixed.json")
        self.assertEqual([entry["name"] for entry in entries], ["mixed-good", "mixed-gotcha"])
        self.assertEqual(len(problems), 3)
        self.assertTrue(any("mixed-no-statement" in problem for problem in problems))
        self.assertTrue(any("position 3" in problem for problem in problems))
        self.assertTrue(any("used twice" in problem for problem in problems))

    def test_required_fields_of_each_kind(self) -> None:
        for rule in ({"name": "r"}, {"name": "r", "statement": ""}, {"name": "r", "statement": 4}):
            self.assertEqual(self.problems_of({"rules": [rule]})[0], [])
        for gotcha in ({"name": "g", "trap": "t", "cause": "c"}, {"name": "g", "trap": "t", "do": "d"}, {"name": "g", "cause": "c", "do": "d"}):
            self.assertEqual(self.problems_of({"gotchas": [gotcha]})[0], [])

    def test_optional_fields_of_the_wrong_form_are_problems(self) -> None:
        base = {"name": "r", "statement": "s"}
        bad = (
            {"why": ""},
            {"parts": "x"},
            {"parts": [{"label": "a"}]},
            {"prefer": {"lines": ["x"]}},
            {"avoid": {"type": "text", "lines": "x"}},
            {"avoid": {"type": "text", "lines": [1]}},
            {"wiring": []},
            {"wiring": {"platforms": "mac"}},
        )
        for extra in bad:
            with self.subTest(extra=extra):
                entries, problems = self.problems_of({"rules": [{**base, **extra}]})
                self.assertEqual((entries, len(problems)), ([], 1))

    def test_the_mark_of_an_example_is_accepted_and_is_no_field_of_the_entry(self) -> None:
        entries, problems = self.problems_of({"rules": [{"name": "r", "statement": "s", "example": True}]})
        self.assertEqual((len(entries), problems), (1, []))
        self.assertNotIn("example", entries[0]["fields"])

    def test_metadata_is_accepted_and_never_reaches_the_entry(self) -> None:
        metadata = {"date_created": "2026-01-02", "date_modified": "2026-01-03", "enforced_by": "a+b", "background": "Why it exists."}
        entries, problems = self.problems_of({"rules": [{"name": "r", "statement": "s", "metadata": metadata}], "gotchas": [{"name": "g", "trap": "t", "cause": "c", "do": "d", "metadata": metadata}]})
        self.assertEqual((len(entries), problems), (2, []))
        self.assertTrue(all("metadata" not in entry["fields"] for entry in entries))

    def test_wrong_metadata_is_a_problem_and_the_entry_stays(self) -> None:
        dates = {"date_created": "2026-01-02", "date_modified": "2026-01-02"}
        for metadata in ([], {}, {"date_created": "2026-01-02"}, {**dates, "date_modified": "2026-01-01"}, {**dates, "date_created": "20260102"}, {**dates, "date_modified": "2026-13-01"}, {**dates, "background": ""}, {**dates, "enforced_by": 3}, {**dates, "date": "2026-01-02"}):
            with self.subTest(metadata=metadata):
                entries, problems = self.problems_of({"rules": [{"name": "r", "statement": "s", "metadata": metadata}]})
                self.assertEqual((len(entries), len(problems)), (1, 1))

    def test_a_wiring_item_the_validator_does_not_know_is_left_to_the_baseline(self) -> None:
        entries, problems = self.problems_of({"rules": [{"name": "r", "statement": "s", "wiring": {"platforms": ["beos"]}}]})
        self.assertEqual((len(entries), problems), (1, []))


class LimitsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.path = Path(self._temporary.name) / "act.json"

    def run_with(self, document: dict, limits: dict):
        """Run the validator on an activity made of the given parts."""
        self.path.write_text(json.dumps({"name": "act", "load_when": "Load when acting.", **document}), encoding="utf-8")
        return run_on(self.path, limits)

    def rule(self, **fields) -> dict:
        """Build a rule document with the given fields."""
        return {"rules": [{"name": "r", "statement": "s", **fields}]}

    def test_no_limit_means_none(self) -> None:
        document = self.rule(why="w" * 5000, parts=[{"label": "a", "text": "t" * 5000}] * 20)
        self.assertEqual(self.run_with(document, {})[1], [])
        self.assertEqual(self.run_with(document, {"rule": {}, "activity": {}})[1], [])

    def test_each_cap_of_a_rule_gives_one_warning_and_keeps_the_entry(self) -> None:
        example = {"type": "text", "lines": ["abcdef", "ghi"]}
        cases = (
            ("statement_chars", 3, "statement", {}),
            ("why_chars", 3, "why", {"why": "abcd"}),
            ("max_parts", 1, "parts", {"parts": [{"label": "a", "text": "b"}, {"label": "c", "text": "d"}]}),
            ("part_chars", 2, "part a", {"parts": [{"label": "a", "text": "bcd"}]}),
            ("example_lines", 1, "prefer", {"prefer": example}),
            ("example_chars", 5, "avoid", {"avoid": example}),
            ("entry_chars", 9, "the entry", {"why": "abcd"}),
        )
        for key, limit, named, fields in cases:
            with self.subTest(key=key):
                document = {"rules": [{"name": "r", "statement": "statement", **fields}]}
                entries, problems = self.run_with(document, {"rule": {key: limit}})
                self.assertEqual(([entry["name"] for entry in entries], len(problems)), (["r"], 1), problems)
                self.assertIn(named, problems[0])

    def test_an_entry_with_a_fault_of_form_and_a_cap_is_left_out_and_reports_both(self) -> None:
        document = self.rule(statement="long", why="")
        entries, problems = self.run_with(document, {"rule": {"statement_chars": 1}})
        self.assertEqual((entries, len(problems)), ([], 2), problems)

    def test_an_entry_at_the_limit_is_valid(self) -> None:
        document = self.rule(why="abcd")
        self.assertEqual(self.run_with(document, {"rule": {"statement_chars": 1, "why_chars": 4}})[1], [])

    def test_each_cap_of_a_gotcha_warns(self) -> None:
        for key, field in (("trap_chars", "trap"), ("cause_chars", "cause"), ("do_chars", "do")):
            with self.subTest(key=key):
                gotcha = {"name": "g", "trap": "abc", "cause": "abc", "do": "abc"}
                entries, problems = self.run_with({"gotchas": [gotcha]}, {"gotcha": {key: 2}})
                self.assertEqual(([entry["name"] for entry in entries], len(problems)), (["g"], 1))
                self.assertIn(field, problems[0])

    def test_the_groups_are_kept_apart(self) -> None:
        gotcha = {"gotchas": [{"name": "g", "trap": "abc", "cause": "abc", "do": "abc"}]}
        self.assertEqual(self.run_with(gotcha, {"rule": {"statement_chars": 1}})[1], [])
        self.assertEqual(self.run_with(self.rule(), {"gotcha": {"trap_chars": 1}})[1], [])

    def test_a_load_when_over_its_limit_is_reported_and_the_activity_and_its_entries_stay(self) -> None:
        entries, problems = self.run_with(self.rule(), {"activity": {"load_when_chars": 3}})
        self.assertEqual([entry["name"] for entry in entries], ["r"])
        self.assertEqual(len(problems), 1)
        self.assertIn("load_when", problems[0])
