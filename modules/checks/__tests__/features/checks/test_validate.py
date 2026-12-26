"""Tests of the validator of checks: the entry of a valid check, and each problem of one that is not."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from baseline.features.content.validator import load_validator, run_validator
from lib.__tests__.links import make_link
from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "checks_test_case.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
VALIDATOR = MODULE_FOLDER / "features" / "checks" / "validate.py"
FIXTURE_CHECK = MODULE_FOLDER / "__fixtures__" / "features" / "checks" / "oven-temperature"
REQUIRED = "when: before_write\non_finding: warns\n"

# CORE - TESTS ---------------------------------------------------------------- #


class ValidatorTest(kit.ChecksTestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.validate, problem = load_validator(VALIDATOR)
        assert problem is None, problem
        cls.validate = staticmethod(cls.validate)

    def make(self, name: str = "a-check", frontmatter: str = REQUIRED, script: str = "scripts/check.py") -> Path:
        """Write the folder of a check with the given frontmatter and script."""
        folder = self.root / name
        (folder / "scripts").mkdir(parents=True, exist_ok=True)
        (folder / "README.md").write_text(f"---\n{frontmatter}---\n\nA question?\n", encoding="utf-8")
        if script:
            (folder / script).write_text("raise SystemExit(0)\n", encoding="utf-8")
        return folder

    def problems_of(self, folder: Path) -> str:
        """Run the validator on a folder that must give no entry, giving its problems as one text."""
        entries, problems = run_validator(self.validate, folder, {})
        self.assertEqual(entries, [])
        self.assertTrue(problems)
        return "; ".join(problems)

    def test_a_check_is_one_entry_named_by_its_folder_with_its_fields_and_an_absolute_script(self) -> None:
        entries, problems = run_validator(self.validate, FIXTURE_CHECK, {})
        self.assertEqual(problems, [])
        [entry] = entries
        self.assertEqual(entry["name"], FIXTURE_CHECK.name)
        self.assertEqual(entry["fields"]["script"], str(FIXTURE_CHECK / "scripts" / "check.py"))
        self.assertIs(entry["fields"]["enabled"], False)
        self.assertEqual(entry["fields"]["wiring"]["agent_brands"], ["pantry"])
        self.assertEqual(entry["fields"]["filetypes"], ["recipes/**/*.md"])

    def test_a_check_with_the_required_fields_only_is_valid_and_states_no_optional_field(self) -> None:
        [entry], problems = run_validator(self.validate, self.make(), {})
        self.assertEqual((problems, sorted(entry["fields"])), ([], ["on_finding", "script", "when"]))

    def test_the_rule_is_a_field_of_the_entry(self) -> None:
        [entry], problems = run_validator(self.validate, self.make(frontmatter=REQUIRED + "rule: preheat-first\n"), {})
        self.assertEqual((problems, entry["fields"]["rule"]), ([], "preheat-first"))

    def test_the_facts_that_a_check_needs_are_a_field_of_the_entry(self) -> None:
        [entry], problems = run_validator(self.validate, self.make(frontmatter=REQUIRED + "needs: [\"new_text\", \"prompt\"]\n"), {})
        self.assertEqual((problems, entry["fields"]["needs"]), ([], ["new_text", "prompt"]))

    def test_each_result_is_a_value_of_on_finding(self) -> None:
        for on_finding in ("warns", "pauses", "corrects", "blocks"):
            with self.subTest(on_finding=on_finding):
                [entry], problems = run_validator(self.validate, self.make(on_finding, f"when: before_write\non_finding: {on_finding}\n"), {})
                self.assertEqual((problems, entry["fields"]["on_finding"]), ([], on_finding))

    def test_a_problem_of_the_metadata_keeps_the_check_and_the_metadata_never_reaches_the_entry(self) -> None:
        dated = "metadata:\n  date_created: 2026-01-02\n  date_modified: 2026-01-02\n"
        for name, metadata, count in (("dated", dated, 0), ("undated", "metadata:\n  background: Why.\n", 1)):
            with self.subTest(name):
                entries, problems = run_validator(self.validate, self.make(name, REQUIRED + metadata), {})
                self.assertEqual((len(entries), len(problems)), (1, count))
                self.assertNotIn("metadata", entries[0]["fields"])

    def test_an_item_that_is_no_folder_with_a_readme_is_a_problem(self) -> None:
        self.problems_of(self.root / "absent")
        (self.root / "plain.md").write_text("x\n", encoding="utf-8")
        self.problems_of(self.root / "plain.md")

    def test_a_name_of_another_form_is_a_problem(self) -> None:
        self.assertIn("name", self.problems_of(self.make("Bad_Name")))

    def test_each_wrong_field_is_a_problem_that_names_it(self) -> None:
        cases = (
            ("on_finding: warns\n", "when"),
            ("when: prompt\n", "on_finding"),
            ("when: prompt\non_finding: shouts\n", "on_finding"),
            (REQUIRED + "enabled: perhaps\n", "enabled"),
            (REQUIRED + 'rule: ""\n', "rule"),
            (REQUIRED + "filetypes: notes\n", "filetypes"),
            (REQUIRED + "needs: prompt\n", "needs"),
            (REQUIRED + 'needs: ["prompt", "weather"]\n', "needs"),
            (REQUIRED + 'filetypes: ["./a"]\n', "./"),
            (REQUIRED + "wiring:\n  platforms: mac\n", "platforms"),
        )
        for number, (frontmatter, word) in enumerate(cases):
            with self.subTest(frontmatter=frontmatter):
                self.assertIn(word, self.problems_of(self.make(f"check-{number}", frontmatter)))

    def test_a_check_without_its_script_is_a_problem(self) -> None:
        self.assertIn("scripts/check.py", self.problems_of(self.make(script="scripts/other.py")))

    def test_a_script_that_leads_outside_the_folder_is_a_problem(self) -> None:
        folder = self.make(script="")
        outside = self.root / "outside.py"
        outside.write_text("raise SystemExit(0)\n", encoding="utf-8")
        make_link(outside, folder / "scripts" / "check.py")
        self.assertIn("outside", self.problems_of(folder))


if __name__ == "__main__":
    unittest.main()
