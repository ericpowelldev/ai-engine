"""Tests of the audit `weak_tests`: a test that asserts nothing, or nothing that can fail, is a finding, and so is an assertion that compares a value with itself, and one that asserts through a helper is none, wherever the helper sits."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

weak_tests = import_module_file(RULES_FOLDER / "weak_tests.py")

# CONSTANTS ---------------------------------------------------------------- #

TEST_PLACE = "__tests__/oven/test_oven.py"
KIT_PLACE = "__tests__/oven/kit.py"

KIT = """import unittest


def check_warm(case, oven):
    case.assertTrue(oven.warm)


def heat(oven):
    return oven


class OvenCase(unittest.TestCase):
    def check_cold(self, oven):
        self.assertFalse(oven.warm)

    def fill(self):
        return 1
"""

NOTHING = (
    "bake()",
    "pass",
    "self.fill()",
    "heat(oven)",
    "assertions = bake()\n        print(assertions)",
    "validator.check_cold(oven)",
)
SURE = (
    "self.assertTrue(True)",
    "self.assertTrue('a text')",
    "self.assertEqual(oven.heat, oven.heat)",
    "self.assertEqual(1, 1, 'the same')",
    "self.assertIsNone(None)",
    "self.assertGreaterEqual(len(trays), 0)",
    "assert True",
    "assert (oven.warm, 'the oven is cold')",
    "assert oven.heat == oven.heat",
    "self.assertTrue(oven.warm or True)",
    "self.assertEqual(bake(), bake())",
    "self.assertEqual(first=bake(oven), second=bake(oven))",
    "self.assertTrue(bake(oven).crust == bake(oven).crust)",
    "self.assertFalse(bake(oven) != bake(oven))",
    "self.assertIn(bake(oven), [bake(oven)])",
    "assert sorted(bake()) == sorted(bake())",
    "kept = bake(oven)\n        self.assertEqual(bake(oven), kept)",
    "self.kept = bake(oven)\n        self.assertEqual(bake(oven), self.kept)",
    "one = bake()\n        other = bake()\n        self.assertEqual(one, other)",
    "one, other = bake(), bake()\n        self.assertEqual(one, other)",
)
PROVES = (
    "self.assertEqual(bake(oven), bake(pan))",
    "self.assertIs(bake(), bake())",
    "assert bake() is bake()",
    "self.assertEqual(next(trays), next(trays))",
    "self.assertNotEqual(bake(), bake())",
    "self.assertFalse(bake() == bake())",
    "self.assertEqual(Tray(1), Tray(1))",
    "self.assertEqual(hash(Tray(1)), hash(Tray(1)))",
    "kept = bake(oven)\n        heat(oven)\n        self.assertEqual(bake(oven), kept)",
    "kept = bake(oven)\n        self.assertTrue(heat(oven))\n        self.assertEqual(bake(oven), kept)",
    "kept = bake(oven)\n        with open(oven):\n            heat(oven)\n        self.assertEqual(bake(oven), kept)",
    "self.assertTrue(oven.warm)",
    "self.assertTrue(True)\n        self.assertTrue(oven.warm)",
    "assert oven.warm",
    "with self.assertRaises(ValueError):\n            bake()",
    "self.fail('never here')",
    "raise AssertionError('never here')",
    "self.addCleanup(self.assertFalse, oven.warm)",
    "runner.assert_called_once()",
    "for tray in trays:\n            self.assertTrue(tray)",
    "check_warm(self, oven)",
    "kit.check_warm(self, oven)",
    "self.check_cold(oven)",
    "self.check_own(oven)",
    "self.check_through(oven)",
    "check_here(self, oven)",
    "assert_from_elsewhere(oven)",
)

# HELPERS ---------------------------------------------------------------- #


def messages_of(files: Dict[str, str]) -> List[str]:
    """Write files into a folder, and give the message of each finding on them."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        for name, text in files.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(text, encoding="utf-8")
        return [finding.message for finding in weak_tests.weak_test_findings([folder / name for name in files], folder, folder)]


def file_with(body: str, base: str = "OvenCase") -> str:
    """Give the text of a file of tests with one test of a body, in a class with a base, beside the helpers of the file."""
    return f"""from .kit import OvenCase, check_warm, heat
from . import kit


def check_here(case, oven):
    case.assertTrue(oven.warm)


class OvenTest({base}):
    def check_own(self, oven):
        self.assertTrue(oven.warm)

    def check_through(self, oven):
        return self.check_cold(oven)

    def test_it(self):
        {body}
"""


# CORE - TESTS ---------------------------------------------------------------- #


class WeakTestsTest(unittest.TestCase):
    def test_a_test_that_asserts_nothing_is_found(self) -> None:
        for body in NOTHING:
            with self.subTest(body):
                self.assertEqual(messages_of({KIT_PLACE: KIT, TEST_PLACE: file_with(body)}), [weak_tests.NO_ASSERTION_MESSAGE.format(name="test_it")])

    def test_a_test_whose_every_assertion_holds_whatever_the_code_does_is_found(self) -> None:
        for body in SURE:
            with self.subTest(body):
                self.assertEqual(messages_of({KIT_PLACE: KIT, TEST_PLACE: file_with(body)}), [weak_tests.SURE_ASSERTIONS_MESSAGE.format(name="test_it")])

    def test_an_assertion_of_the_test_of_its_class_of_a_base_or_of_a_helper_file_proves_something(self) -> None:
        for body in PROVES:
            with self.subTest(body):
                self.assertEqual(messages_of({KIT_PLACE: KIT, TEST_PLACE: file_with(body)}), [])

    def test_an_assertion_that_compares_a_value_with_itself_is_found_beside_one_that_proves_something(self) -> None:
        line = "self.assertEqual(bake(oven), bake(oven))"
        self.assertEqual(messages_of({KIT_PLACE: KIT, TEST_PLACE: file_with(f"self.assertTrue(oven.warm)\n        {line}")}), [weak_tests.SAME_VALUE_MESSAGE.format(line=line)])

    def test_a_helper_file_loaded_by_its_path_counts_as_one_that_is_imported(self) -> None:
        loaded = 'HERE = Path(__file__).resolve().parents[1] / "oven"\nkit = load_python_file(HERE / "kit.py", "oven_kit")\n'
        cases = {"self.check_cold(oven)": 0, "kit.check_warm(self, oven)": 0, "kit.heat(oven)": 1}
        for body, count in cases.items():
            with self.subTest(body):
                text = f"{loaded}\n\nclass OvenTest(kit.OvenCase):\n    def test_it(self):\n        {body}\n"
                self.assertEqual(len(messages_of({KIT_PLACE: KIT, TEST_PLACE: text})), count)

    def test_what_the_class_asserts_after_each_test_and_what_a_base_test_asserts_counts(self) -> None:
        clears = "import unittest\n\n\nclass OvenTest(unittest.TestCase):\n    def tearDown(self):\n        self.assertFalse(oven.warm)\n\n    def test_it(self):\n        bake()\n"
        builds_on = "import unittest\n\n\nclass First(unittest.TestCase):\n    def test_it(self):\n        self.assertTrue(oven.warm)\n\n\nclass Second(First):\n    def test_it(self):\n        super().test_it()\n"
        self.assertEqual(messages_of({TEST_PLACE: clears}), [])
        self.assertEqual(messages_of({TEST_PLACE: builds_on}), [])

    def test_a_function_named_like_a_test_is_one_only_in_a_file_of_tests_without_a_class(self) -> None:
        function = "def test_context():\n    return 1\n"
        self.assertEqual(messages_of({TEST_PLACE: function + "\n\n" + file_with("self.assertTrue(oven.warm)")}), [])
        self.assertEqual(messages_of({"runs/test_run.py": function, "runs/run.py": function}), [])
        self.assertEqual(messages_of({TEST_PLACE: function}), [weak_tests.NO_ASSERTION_MESSAGE.format(name="test_context")])

    def test_a_plain_class_with_such_a_method_is_no_test(self) -> None:
        self.assertEqual(messages_of({TEST_PLACE: "class Oven:\n    def test_heat(self):\n        return 1\n"}), [])


if __name__ == "__main__":
    unittest.main()
