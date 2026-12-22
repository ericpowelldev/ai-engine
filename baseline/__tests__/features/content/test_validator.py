"""Tests of loading a validator file and running it on one item."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.content.validator import load_validator, run_validator

# HELPERS ---------------------------------------------------------------- #


def write_validator(folder: Path, name: str, text: str) -> Path:
    """Write a file into a folder and give its path."""
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


# CORE - VALIDATOR TESTS ---------------------------------------------------------------- #


class LoadValidatorTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        write_validator(self.folder, "module.json", "{}")

    def test_a_file_that_fails_or_lacks_validate_gives_a_problem(self) -> None:
        failing = write_validator(self.folder, "failing.py", "raise RuntimeError('broken')\n")
        lacking = write_validator(self.folder, "lacking.py", "VALUE = 1\n")
        for path in (failing, lacking, self.folder / "absent.py"):
            with self.subTest(path=path.name):
                function, problem = load_validator(path)
                self.assertIsNone(function)
                self.assertTrue(problem)

    def test_a_validator_imports_a_file_beside_it(self) -> None:
        write_validator(self.folder, "bounds.py", "SEEN = 'bounds'\n")
        function, problem = load_validator(write_validator(self.folder, "relative.py", "from .bounds import SEEN\n\ndef validate(path, limits):\n    return [], [SEEN]\n"))
        self.assertIsNone(problem)
        self.assertEqual(run_validator(function, self.folder, {}), ([], ["bounds"]))

    def test_a_validator_runs_and_its_bad_entries_become_problems(self) -> None:
        text = "def validate(path, limits):\n    return [{'name': 'a', 'fields': {}}, {'name': ''}, 'x'], ['seen']\n"
        function, problem = load_validator(write_validator(self.folder, "good.py", text))
        self.assertIsNone(problem)
        entries, problems = run_validator(function, self.folder, {})
        self.assertEqual(entries, [{"name": "a", "fields": {}}])
        self.assertEqual(problems[0], "seen")
        self.assertEqual(len(problems), 3)

    def test_a_validator_that_raises_or_returns_a_wrong_shape_is_a_problem(self) -> None:
        for position, body in enumerate(("raise ValueError('no')", "return None")):
            with self.subTest(body=body):
                path = write_validator(self.folder, f"odd_{position}.py", f"def validate(path, limits):\n    {body}\n")
                function, _ = load_validator(path)
                entries, problems = run_validator(function, self.folder, {})
                self.assertEqual(entries, [])
                self.assertEqual(len(problems), 1)


if __name__ == "__main__":
    unittest.main()
