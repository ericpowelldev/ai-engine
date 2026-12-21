"""Tests of the validator of a check folder, run through the baseline's validator runner."""

# IMPORTS ---------------------------------------------------------------- #

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from baseline.content.validator import load_validator, run_validator
from lib.files.python_file import load_python_file

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "checks"
FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "checks"
VALIDATE = load_python_file(UTILS_FOLDER / "validate.py")
MINIMAL = {"name": "tidy-desk", "when": "prompt", "on_finding": "warns", "script": "check.py"}

# HELPERS ---------------------------------------------------------------- #


def run_on(path: Path):
    """Run the real validator through the baseline's runner, giving its entries and problems."""
    function, problem = load_validator(UTILS_FOLDER / "validate.py")
    assert function is not None, problem
    return run_validator(function, path, {})


# CORE - TESTS ---------------------------------------------------------------- #


class ValidCheckTest(unittest.TestCase):
    def test_a_check_is_one_entry_with_every_field_given_and_an_absolute_script(self) -> None:
        entries, problems = run_on(FIXTURES / "oven-temperature")
        self.assertEqual(problems, [])
        self.assertEqual(len(entries), 1)
        declaration = json.loads((FIXTURES / "oven-temperature" / "check.json").read_text(encoding="utf-8"))
        fields = entries[0]["fields"]
        self.assertEqual(entries[0]["name"], declaration["name"])
        self.assertEqual(fields["script"], str((FIXTURES / "oven-temperature" / declaration["script"]).resolve()))
        for key in ("when", "on_finding", "filetypes", "rule", "enabled", "wiring"):
            self.assertEqual(fields[key], declaration[key])
        self.assertNotIn("name", fields)


class InvalidCheckTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def check_folder(self, declaration, name: str = "tidy-desk", script: str = "check.py") -> Path:
        """Make a check folder with the declaration and a script file, giving its path."""
        folder = self.root / name
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        (folder / script).write_text("raise SystemExit(0)\n", encoding="utf-8")
        text = declaration if isinstance(declaration, str) else json.dumps(declaration)
        (folder / "check.json").write_text(text, encoding="utf-8")
        return folder

    def problem_of(self, declaration, **given) -> str:
        """Give the one problem of a declaration, failing when it has none or the entry stays."""
        entries, problems = run_on(self.check_folder(declaration, **given))
        self.assertEqual(entries, [])
        self.assertEqual(len(problems), 1)
        return problems[0]

    def test_a_minimal_declaration_is_valid(self) -> None:
        entries, problems = run_on(self.check_folder(MINIMAL))
        self.assertEqual(problems, [])
        self.assertEqual(set(entries[0]["fields"]), {"when", "on_finding", "script"})

    def test_a_missing_folder_file_or_declaration_is_a_problem(self) -> None:
        self.assertIn("folder", run_on(self.root / "absent")[1][0])
        (self.root / "file.json").write_text("{}", encoding="utf-8")
        self.assertIn("folder", run_on(self.root / "file.json")[1][0])
        (self.root / "empty").mkdir()
        self.assertIn("cannot read", run_on(self.root / "empty")[1][0])

    def test_bad_json_and_a_document_that_is_not_an_object_are_problems(self) -> None:
        self.assertIn("cannot read", self.problem_of("{ not json"))
        self.assertIn("object", self.problem_of([1], name="other"))

    def test_a_name_that_differs_from_its_folder_leaves_the_check_out(self) -> None:
        entries, problems = run_on(FIXTURES / "wrong-name")
        self.assertEqual(entries, [])
        self.assertIn("differs", problems[0])

    def test_a_missing_or_badly_formed_name_is_a_problem(self) -> None:
        self.assertIn("name is missing", self.problem_of({key: value for key, value in MINIMAL.items() if key != "name"}))
        self.assertIn("lower case", self.problem_of({**MINIMAL, "name": "Tidy_Desk"}, name="Tidy_Desk"))

    def test_each_required_field_must_be_a_text(self) -> None:
        for field in ("when", "on_finding", "script"):
            with self.subTest(field=field):
                self.assertIn(f"{field} is missing", self.problem_of({**MINIMAL, field: " "}))

    def test_on_finding_is_blocks_or_warns(self) -> None:
        self.assertIn("on_finding", self.problem_of({**MINIMAL, "on_finding": "stops"}))

    def test_the_script_must_be_a_file_inside_the_folder(self) -> None:
        self.assertIn("is not a file", self.problem_of({**MINIMAL, "script": "absent.py"}))
        self.assertIn("inside", self.problem_of({**MINIMAL, "script": "../outside.py"}))
        self.assertIn("inside", self.problem_of({**MINIMAL, "script": str(self.root / "outside.py")}))

    def test_a_script_that_is_not_a_python_file_is_a_problem(self) -> None:
        problem = self.problem_of({**MINIMAL, "script": "check.sh"}, script="check.sh")
        self.assertEqual(problem, VALIDATE.NOT_PYTHON_PROBLEM.format(script="check.sh"))

    def test_a_file_pattern_that_can_never_match_is_a_problem_that_names_the_form_to_use(self) -> None:
        for pattern, word in (("labels/*.{txt,md}", "brace"), ("labels/{a}/*.txt", "brace"), ("./labels/*.txt", "without")):
            with self.subTest(pattern=pattern):
                problem = self.problem_of({**MINIMAL, "filetypes": ["labels/*.txt", pattern]})
                self.assertIn(pattern, problem)
                self.assertIn(word, problem)

    def test_each_optional_field_with_a_wrong_form_is_a_problem(self) -> None:
        for field, value, word in (
            ("filetypes", "labels/*.txt", "filetypes"),
            ("filetypes", ["labels/*.txt", 3], "filetypes"),
            ("rule", "", "rule"),
            ("enabled", "yes", "enabled"),
            ("wiring", [], "wiring"),
            ("wiring", {"platforms": "mac"}, "platforms"),
            ("wiring", {"some-brand": 5}, "group for one brand"),
        ):
            with self.subTest(field=field, value=value):
                self.assertIn(word, self.problem_of({**MINIMAL, field: value}))


if __name__ == "__main__":
    unittest.main()
