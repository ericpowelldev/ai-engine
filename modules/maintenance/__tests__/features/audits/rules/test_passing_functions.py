"""Tests of the audit `passing_functions`: a function that hands on all it was given and nothing else is a finding, and one that adds a value or has to have its shape is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

passing_functions = import_module_file(RULES_FOLDER / "passing_functions.py")

# CONSTANTS ---------------------------------------------------------------- #

# The top of the made-up file, and the file of what it calls.
IMPORTS = "import json\n\nfrom lib import scales\nfrom lib.scales import SIZES, weigh\n\n\n"
SCALES = 'SIZES = {}\n\n\ndef weigh(loaf, unit="kg"):\n    return loaf, unit\n'

# HELPERS ---------------------------------------------------------------- #


def names_of(code: str, use: str = "") -> List[str]:
    """Write a file with some code after its imports, beside the file of what it calls and one that uses it, and give the function that the message of each finding names."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        for name, text in (("oven.py", IMPORTS + code), ("scales.py", SCALES), ("shop.py", use)):
            (folder / name).write_text(text, encoding="utf-8")
        findings = passing_functions.passing_function_findings([folder / "oven.py"], [folder / "scales.py", folder / "shop.py"], folder)
        return [finding.message.split()[2] for finding in findings]


# CORE - TESTS ---------------------------------------------------------------- #


class PassingFunctionsTest(unittest.TestCase):
    def test_a_function_that_hands_on_all_it_was_given_is_found(self) -> None:
        for code in (
            'def heat(loaf):\n    """Heat it."""\n    return weigh(loaf)',
            "def heat(loaf):\n    found = weigh(loaf)\n    return found",
            "def heat(loaf, *, unit):\n    return scales.weigh(unit=unit, loaf=loaf)",
            "def heat(*loaves, **options):\n    weigh(*loaves, **options)",
            "async def heat(loaf):\n    return await scales.weigh(loaf)",
            'def heat(loaf, unit="kg"):\n    return weigh(loaf, unit)',
            "def heat():\n    return json.dumps()",
            "class Oven:\n    @staticmethod\n    def heat(text):\n        return json.loads(text)",
            "class Oven:\n    def heat(self, loaf):\n        self.bake(loaf)",
        ):
            with self.subTest(code=code):
                self.assertEqual(names_of(code), ["heat"])

    def test_a_function_that_adds_a_value_a_check_or_a_choice_is_no_finding(self) -> None:
        for code in (
            'def heat(loaf, unit="lb"):\n    return weigh(loaf, unit)',
            'def heat(loaf):\n    return weigh(loaf, "lb")',
            "def heat(loaf, unit):\n    return weigh(loaf)",
            "def heat(loaf):\n    return weigh(loaf[0])",
            "def heat(loaf):\n    return weigh(loaf, loaf)",
            "def heat(loaf):\n    assert loaf\n    return weigh(loaf)",
            "def heat(size):\n    return SIZES.get(size)",
            "def heat(phase):\n    return phase.upper()",
            "def heat(use, loaf):\n    return use(loaf)",
            "class Oven:\n    def heat(self, loaf):\n        return self.trays.get(loaf)",
        ):
            with self.subTest(code=code):
                self.assertEqual(names_of(code), [])

    def test_a_function_that_something_calls_in_its_shape_is_no_finding(self) -> None:
        code = "def heat(loaf):\n    return weigh(loaf)\n"
        for name, text, use in (
            ("in a table", f'{code}\n\nTABLE = {{"heat": heat}}', ""),
            ("by a text of another file", code, 'getattr(oven, "heat")'),
            ("by a decorator", f"@cached\n{code}", ""),
            ("by a base", "class Oven(json.JSONEncoder):\n    def heat(self, loaf):\n        return self.encode(loaf)", ""),
            ("by the class beside it", "class Oven:\n    def heat(self, loaf):\n        return self.bake(loaf)", "class Fire:\n    def heat(self, loaf):\n        return loaf"),
            ("as the entry point", "def main():\n    return weigh()", ""),
        ):
            with self.subTest(name):
                self.assertEqual(names_of(text, use), [])

    def test_a_method_that_only_calls_a_private_one_of_its_object_is_found_whoever_calls_it(self) -> None:
        self.assertEqual(names_of("class Oven:\n    def heat(self, loaf):\n        self._bake(loaf)", "class Fire:\n    def heat(self, loaf):\n        return loaf\n\n\nRUN = Fire().heat"), ["heat"])


if __name__ == "__main__":
    unittest.main()
