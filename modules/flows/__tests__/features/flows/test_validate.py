"""Tests of the validator of a flow folder."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.features.content.validator import load_validator, run_validator
from lib.documents.frontmatter import split_document
from lib.documents.item import DOCUMENTS_FIELD, SKILLS_FIELD
from lib.forms.skill import TRIGGERED_BY_ANY, TRIGGERED_BY_ARCHITECT

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
VALIDATOR = MODULE_FOLDER / "features" / "flows" / "validate.py"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "flows"
README_TEXT = "---\ndescription: A flow.\n---\n\n# Flow\n"
SKILL_TEXT = "---\ndescription: A skill.\n---\n\nBody.\n"

# HELPERS ---------------------------------------------------------------- #


def run_on(path: Path, limits: Optional[dict] = None):
    """Run the real validator through the baseline's runner with the given limits, giving its entries and problems."""
    function, problem = load_validator(VALIDATOR)
    assert function is not None, problem
    return run_validator(function, path, limits or {})


def body_of(path: Path) -> str:
    """Give the body of a fixture document as the library's reader splits it."""
    _group, body, _problem = split_document(path.read_text(encoding="utf-8"))
    return body


# CORE - TESTS ---------------------------------------------------------------- #


class ValidFlowTest(unittest.TestCase):
    def test_a_flow_folder_is_one_entry_named_after_it(self) -> None:
        flow = FIXTURES / "order"
        entries, problems = run_on(flow)
        self.assertEqual(problems, [])
        self.assertEqual([entry["name"] for entry in entries], ["order"])
        fields = entries[0]["fields"]
        self.assertEqual(sorted(fields), sorted(["body", "description", DOCUMENTS_FIELD, SKILLS_FIELD, "wiring"]))
        group, readme, _problem = split_document((flow / "README.md").read_text(encoding="utf-8"))
        self.assertEqual((fields["description"], fields["wiring"]), (group["description"], group["wiring"]))
        self.assertEqual(fields["body"], readme)
        self.assertEqual(fields[DOCUMENTS_FIELD], {path.stem: body_of(path) for path in (flow / "end.md", flow / "pricing-notes.md", flow / "start.md")})

    def test_each_folder_of_skills_is_a_skill_with_the_plain_case_for_each_missing_field(self) -> None:
        entries, _problems = run_on(FIXTURES / "order")
        skills = entries[0]["fields"][SKILLS_FIELD]
        self.assertEqual(sorted(skills), ["bake", "take"])
        group, body, _problem = split_document((FIXTURES / "order" / "skills" / "take" / "README.md").read_text(encoding="utf-8"))
        self.assertEqual(
            skills["take"],
            {"description": group["description"], "input": group["input"], "triggered_by": TRIGGERED_BY_ANY, "filetypes": [], "wiring": {}, "body": body, DOCUMENTS_FIELD: {}},
        )
        self.assertEqual(skills["bake"]["triggered_by"], TRIGGERED_BY_ARCHITECT)
        self.assertEqual(sorted(skills["bake"]["wiring"]), ["brandx"])


class InvalidFlowTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.flow = Path(temporary.name) / "demo"
        self.write("README.md", README_TEXT)

    def write(self, name: str, text: str) -> None:
        """Write a file in the flow folder."""
        path = self.flow / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_a_flow_with_only_a_readme_is_valid(self) -> None:
        entries, problems = run_on(self.flow)
        self.assertEqual(problems, [])
        fields = entries[0]["fields"]
        self.assertEqual((fields[SKILLS_FIELD], fields[DOCUMENTS_FIELD], fields["wiring"]), ({}, {}, {}))

    def test_a_problem_of_the_metadata_keeps_the_flow_and_the_metadata_never_reaches_the_entry(self) -> None:
        self.write("README.md", "---\ndescription: A flow.\nmetadata:\n  origin: x\n---\n")
        entries, problems = run_on(self.flow)
        self.assertEqual((len(entries), problems), (1, ["README.md: metadata has an unknown field: origin"]))
        self.assertNotIn("metadata", entries[0]["fields"])

    def test_an_item_that_is_no_folder_with_a_readme_is_no_flow(self) -> None:
        (self.flow / "README.md").unlink()
        self.write("solo.md", README_TEXT)
        for path in (self.flow, self.flow / "solo.md"):
            entries, problems = run_on(path)
            self.assertEqual((entries, len(problems)), ([], 1), path.name)

    def test_a_flow_whose_name_holds_the_separator_is_left_out_whole(self) -> None:
        folder = self.flow.rename(self.flow.parent / "a--b")
        entries, problems = run_on(folder)
        self.assertEqual((entries, len(problems)), ([], 1))
        self.assertIn("may not hold --", problems[0])

    def test_a_skill_or_a_document_whose_name_holds_the_separator_is_left_out_alone(self) -> None:
        self.write("skills/good/README.md", SKILL_TEXT)
        self.write("skills/a--b/README.md", SKILL_TEXT)
        self.write("c--d.md", "plain\n")
        entries, problems = run_on(self.flow)
        fields = entries[0]["fields"]
        self.assertEqual((list(fields[SKILLS_FIELD]), fields[DOCUMENTS_FIELD]), (["good"], {}))
        self.assertEqual(len(problems), 2)
        self.assertTrue(all("may not hold --" in problem for problem in problems))

    def test_a_readme_with_a_problem_leaves_the_flow_out(self) -> None:
        unreadable = "---\ndescription: A flow.\n"
        cases = {
            "# No frontmatter\n": "has no frontmatter",
            unreadable: split_document(unreadable)[2],
            "---\nwiring:\n  platforms: []\n---\nBody\n": "description must be a text with something in it",
            "---\ndescription: A flow.\nwiring:\n  agent_roles: [\"main\"]\n---\n": "wiring agent_roles does not apply here",
            "---\ndescription: A flow.\nwiring:\n  platforms: mac\n---\n": "wiring platforms must be a list of text",
        }
        for text, expected in cases.items():
            self.write("README.md", text)
            self.assertEqual(run_on(self.flow), ([], [f"README.md: {expected}"]), text)

    def test_a_description_over_the_cap_keeps_the_flow_and_the_skill_with_one_warning_each(self) -> None:
        long_text = "---\ndescription: " + "x" * 20 + "\n---\n"
        self.write("skills/take/README.md", long_text)
        entries, problems = run_on(self.flow, {"description_chars": len("x" * 19)})
        self.assertEqual(list(entries[0]["fields"][SKILLS_FIELD]), ["take"])
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("skills/take: README.md: "), problems)
        self.write("README.md", long_text)
        entries, problems = run_on(self.flow, {"description_chars": 10})
        self.assertEqual((len(entries), len(problems)), (1, 2), problems)
        self.assertEqual((len(run_on(self.flow)[0]), run_on(self.flow)[1]), (1, []))

    def test_a_flow_with_a_fault_of_form_and_a_cap_is_left_out_and_reports_both(self) -> None:
        self.write("README.md", "---\ndescription: A flow.\nwiring:\n  platforms: mac\n---\n")
        entries, problems = run_on(self.flow, {"description_chars": 3})
        self.assertEqual((entries, len(problems)), ([], 2), problems)

    def test_a_start_or_end_that_cannot_be_read_leaves_out_the_flow_with_its_problem(self) -> None:
        for name, other in (("start.md", "end.md"), ("end.md", "start.md")):
            self.write(name, SKILL_TEXT)
            self.write(other, "")
            entries, problems = run_on(self.flow)
            self.assertEqual(entries, [], name)
            self.assertEqual(len(problems), 1)
            self.assertIn(name, problems[0])

    def test_an_empty_start_and_end_are_accepted(self) -> None:
        self.write("start.md", "")
        self.write("end.md", "")
        entries, problems = run_on(self.flow)
        self.assertEqual((list(entries[0]["fields"][DOCUMENTS_FIELD]), problems), (["end", "start"], []))

    def test_a_skill_with_a_problem_is_left_out_and_the_others_stay(self) -> None:
        self.write("skills/good/README.md", SKILL_TEXT)
        self.write("skills/loose.md", SKILL_TEXT)
        self.write("skills/untold/README.md", "---\ndescription: x\ntriggered_by: sometimes\n---\n")
        self.write("skills/wordless/README.md", "---\ntriggered_by: any\n---\nBody\n")
        entries, problems = run_on(self.flow)
        self.assertEqual(list(entries[0]["fields"][SKILLS_FIELD]), ["good"])
        self.assertEqual([problem.split(":")[0] for problem in problems], ["skills/loose.md", "skills/untold", "skills/wordless"])


if __name__ == "__main__":
    unittest.main()
