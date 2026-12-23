"""Tests of the audit `names_of_tests`: a test file whose name shares no word with its code is a finding, and one named for what it imports, loads, runs, or mirrors is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

names_of_tests = import_module_file(RULES_FOLDER / "names_of_tests.py")

# HELPERS ---------------------------------------------------------------- #


def names_found(name: str, code: str) -> List[str]:
    """Write a test file beside a made-up part `features/till/`, and give the name of each file with a finding."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        for relative, text in (("features/till/drawer.py", ""), (f"__tests__/features/till/{name}", code)):
            (folder / relative).parent.mkdir(parents=True, exist_ok=True)
            (folder / relative).write_text(text + "\n", encoding="utf-8")
        return [Path(finding.path).name for finding in names_of_tests.name_of_test_findings([folder / "__tests__" / "features" / "till" / name], folder)]


# CORE - TESTS ---------------------------------------------------------------- #


class NamesOfTestsTest(unittest.TestCase):
    def test_a_name_that_no_code_of_the_test_uses_is_found(self) -> None:
        for code in (
            "from features.till.count import count_coins\n\ncount_coins()",
            'count = load_python_file("features/till/count.py")',
            '"""Tests of the oven."""\n\nfrom features.till import count\n\n\nclass OvenTest:\n    def test_the_oven(self):\n        count.total()',
        ):
            with self.subTest(code=code):
                self.assertEqual(names_found("test_oven.py", code), ["test_oven.py"])

    def test_a_name_with_a_word_of_the_code_is_no_finding(self) -> None:
        for name, code in (
            ("test_count.py", "from features.till.count import total"),
            ("test_coin_counting.py", "from features.till import count"),
            ("test_known_ovens.py", "print(shop.KnownOven)"),
            ("test_known_ovens.py", "print(KNOWN_OVEN)"),
            ("test_idle_wrap_skill.py", 'run("content/skills/idle-wrap")'),
        ):
            with self.subTest(name=name, code=code):
                self.assertEqual(names_found(name, code), [])

    def test_a_name_of_the_place_that_the_test_mirrors_and_a_helper_are_no_finding(self) -> None:
        self.assertEqual(names_found("test_drawer.py", "open_shop()"), [])
        self.assertEqual(names_found("oven_test_case.py", "open_shop()"), [])


if __name__ == "__main__":
    unittest.main()
