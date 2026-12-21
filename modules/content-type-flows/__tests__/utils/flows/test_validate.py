"""Tests of the validator of a flow folder."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.content.steps import DOCUMENTS_FIELD
from baseline.content.validator import load_validator, run_validator
from lib.documents.frontmatter import split_document

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "flows"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "flows"
README_TEXT = "---\ndescription: A flow.\n---\n\n# Flow\n"
GUIDE_TEXT = "---\ndescription: A guide.\n---\n\nBody.\n"

# HELPERS ---------------------------------------------------------------- #


def run_on(path: Path, limits: Optional[dict] = None):
    """Run the real validator through the baseline's runner with the given limits, giving its entries and problems."""
    function, problem = load_validator(UTILS_FOLDER / "validate.py")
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
        self.assertEqual(sorted(fields), sorted([DOCUMENTS_FIELD, "description", "guides", "metadata", "readme", "wiring"]))
        group, readme, _problem = split_document((flow / "README.md").read_text(encoding="utf-8"))
        self.assertEqual((fields["description"], fields["wiring"], fields["metadata"]), (group["description"], group["wiring"], group["metadata"]))
        self.assertEqual(fields["readme"], readme)
        self.assertEqual(fields[DOCUMENTS_FIELD], {path.stem: body_of(path) for path in (flow / "end.md", flow / "pricing-notes.md", flow / "start.md")})

    def test_each_document_with_frontmatter_is_a_guide_with_the_plain_case_for_each_missing_field(self) -> None:
        entries, _problems = run_on(FIXTURES / "order")
        bake, take = entries[0]["fields"]["guides"]
        group, body, _problem = split_document((FIXTURES / "order" / "take.md").read_text(encoding="utf-8"))
        self.assertEqual(
            take,
            {"name": "take", "description": group["description"], "input": group["input"], "trigger": "auto", "wiring": {}, "metadata": {}, "body": body},
        )
        self.assertEqual((bake["name"], bake["trigger"]), ("bake", "manual"))
        self.assertEqual(sorted(bake["wiring"]), ["brandx"])


class InvalidFlowTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.flow = Path(temporary.name) / "demo"
        self.flow.mkdir()

    def write(self, name: str, text: str) -> None:
        """Write a document in the flow folder."""
        (self.flow / name).write_text(text, encoding="utf-8")

    def test_a_flow_with_only_a_readme_is_valid(self) -> None:
        self.write("README.md", README_TEXT)
        entries, problems = run_on(self.flow)
        self.assertEqual(problems, [])
        fields = entries[0]["fields"]
        self.assertEqual((fields["guides"], fields[DOCUMENTS_FIELD]), ([], {}))
        self.assertEqual((fields["wiring"], fields["metadata"]), ({}, {}))

    def test_a_flow_that_is_not_a_folder_is_a_problem(self) -> None:
        self.write("solo.md", README_TEXT)
        self.assertEqual(run_on(self.flow / "solo.md"), ([], ["solo.md: a flow is a folder"]))

    def test_a_flow_named_none_is_a_flow(self) -> None:
        folder = self.flow.parent / "none"
        folder.mkdir()
        (folder / "README.md").write_text(README_TEXT, encoding="utf-8")
        entries, problems = run_on(folder)
        self.assertEqual(problems, [])
        self.assertEqual([entry["name"] for entry in entries], [folder.name])

    def test_a_flow_whose_name_holds_the_separator_is_left_out_whole(self) -> None:
        folder = self.flow.parent / "a--b"
        folder.mkdir()
        (folder / "README.md").write_text(README_TEXT, encoding="utf-8")
        entries, problems = run_on(folder)
        self.assertEqual((entries, len(problems)), ([], 1))
        self.assertIn("may not hold --", problems[0])

    def test_a_guide_or_a_document_whose_name_holds_the_separator_is_left_out_alone(self) -> None:
        self.write("README.md", README_TEXT)
        self.write("good.md", GUIDE_TEXT)
        self.write("a--b.md", GUIDE_TEXT)
        self.write("c--d.md", "plain\n")
        entries, problems = run_on(self.flow)
        fields = entries[0]["fields"]
        self.assertEqual(([guide["name"] for guide in fields["guides"]], fields[DOCUMENTS_FIELD]), (["good"], {}))
        self.assertEqual(len(problems), 2)
        self.assertTrue(all("may not hold --" in problem for problem in problems))

    def test_a_flow_without_a_readme_is_left_out(self) -> None:
        self.write("take.md", GUIDE_TEXT)
        self.assertEqual(run_on(self.flow), ([], ["README.md: the flow has no README"]))

    def test_a_readme_with_a_problem_leaves_the_flow_out(self) -> None:
        cases = {
            "# No frontmatter\n": "the README needs frontmatter with a description",
            "---\nmetadata:\n  date: x\n---\nBody\n": "description must be a text with something in it",
            "---\ndescription: A flow.\nwiring:\n  agent_roles: [\"main\"]\n---\n": "wiring agent_roles does not apply here",
            "---\ndescription: A flow.\nwiring:\n  platforms: mac\n---\n": "wiring platforms must be a list of text",
            "---\ndescription: A flow.\nwiring:\n  agent_brands: [1]\n---\n": "wiring agent_brands must be a list of text",
            "---\ndescription: A flow.\nwiring:\n  Brand_X:\n    model: small\n---\n": "wiring Brand_X is no brand's name: lowercase letters and digits joined by single hyphens",
            "---\ndescription: A flow.\nmetadata: soon\n---\n": "metadata must be a group",
        }
        for text, expected in cases.items():
            self.write("README.md", text)
            self.assertEqual(run_on(self.flow), ([], [f"README.md: {expected}"]), text)

    def test_a_readme_whose_frontmatter_cannot_be_read_leaves_the_flow_out(self) -> None:
        text = "---\ndescription: A flow.\n"
        _group, _body, expected = split_document(text)
        self.write("README.md", text)
        self.assertEqual(run_on(self.flow), ([], [f"README.md: {expected}"]))

    def test_a_description_over_its_limit_is_a_problem_and_a_missing_limit_means_none(self) -> None:
        self.write("README.md", "---\ndescription: " + "x" * 20 + "\n---\n")
        self.assertEqual(run_on(self.flow, {"description_chars": 10}), ([], ["README.md: the description is over the limit of description_chars"]))
        self.write("README.md", README_TEXT)
        self.write("take.md", "---\ndescription: " + "x" * 20 + "\n---\n")
        entries, problems = run_on(self.flow, {"description_chars": 10})
        self.assertEqual(problems, ["take.md: the description is over the limit of description_chars"])
        self.assertEqual((len(entries), entries[0]["fields"]["guides"]), (1, []))
        entries, problems = run_on(self.flow, {"description_chars": True})
        self.assertEqual((len(entries[0]["fields"]["guides"]), problems), (1, []))

    def test_a_start_or_end_with_frontmatter_leaves_the_flow_out(self) -> None:
        self.write("README.md", README_TEXT)
        self.write("start.md", GUIDE_TEXT)
        self.write("end.md", "plain\n")
        self.assertEqual(run_on(self.flow), ([], ["start.md: start.md and end.md take no frontmatter"]))

    def test_a_guide_with_a_problem_is_left_out_and_the_others_stay(self) -> None:
        self.write("README.md", README_TEXT)
        self.write("good.md", GUIDE_TEXT)
        self.write("no-description.md", "---\ntrigger: auto\n---\nBody\n")
        self.write("bad-trigger.md", "---\ndescription: x\ntrigger: sometimes\n---\n")
        self.write("bad-input.md", "---\ndescription: x\ninput: [1]\n---\n")
        self.write("bad-brands.md", "---\ndescription: x\nwiring:\n  agent_brands: [1]\n---\n")
        self.write("bad-platforms.md", "---\ndescription: x\nwiring:\n  platforms: [true]\n---\n")
        entries, problems = run_on(self.flow)
        self.assertEqual([guide["name"] for guide in entries[0]["fields"]["guides"]], ["good"])
        self.assertEqual(
            problems,
            [
                "bad-brands.md: wiring agent_brands must be a list of text",
                "bad-input.md: input must be a text",
                "bad-platforms.md: wiring platforms must be a list of text",
                "bad-trigger.md: trigger must be one of auto, by_name, manual",
                "no-description.md: description must be a text with something in it",
            ],
        )

    def test_a_folder_a_file_that_is_not_markdown_and_a_hidden_file_do_not_enter_the_flow(self) -> None:
        self.write("README.md", README_TEXT)
        self.write("data.csv", "a,b")
        self.write(".hidden.md", GUIDE_TEXT)
        (self.flow / "inner").mkdir()
        entries, problems = run_on(self.flow)
        self.assertEqual(entries[0]["fields"]["guides"], [])
        self.assertEqual(
            problems,
            [
                "data.csv: a flow folder holds markdown documents only, so it is left out",
                "inner: a flow folder holds markdown documents only, so it is left out",
            ],
        )


if __name__ == "__main__":
    unittest.main()
