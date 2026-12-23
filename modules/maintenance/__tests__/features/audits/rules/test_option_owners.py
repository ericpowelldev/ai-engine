"""Tests of the audit `option_owners`: a feature that reads an option of another one is a finding, and one that reads its own, a shared one, or a key of another object is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

option_owners = import_module_file(RULES_FOLDER / "option_owners.py")

# CONSTANTS ---------------------------------------------------------------- #

# The options and the features of a made-up module, whose group `limits` belongs to no feature.
OPTIONS = {"oven": {"heat": 5, "trays": 2}, "till": {"coins": 3}, "limits": {"loaves": 9}}
FEATURES = ("oven", "till")

# HELPERS ---------------------------------------------------------------- #


def lines_of(code: str, place: str = "features/till/count.py") -> List[int]:
    """Write a file of the made-up module, and give the line of each finding on it."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / place).parent.mkdir(parents=True)
        (folder / place).write_text(code + "\n", encoding="utf-8")
        return [finding.line for finding in option_owners.option_owner_findings([folder / place], folder, OPTIONS, FEATURES, [])]


# CORE - TESTS ---------------------------------------------------------------- #


class OptionOwnersTest(unittest.TestCase):
    def test_an_option_of_another_feature_is_found_where_it_is_read(self) -> None:
        for code, line in (
            ('heat = options["heat"]', 1),
            ('heat = module_settings.get("heat", 1)', 1),
            ('heat = context.options["oven"]["heat"]', 1),
            ('heat = number_in(options, "heat")', 1),
            ('HEAT_OPTION = "heat"\nheat = row[HEAT_OPTION]', 2),
            ('own = context.options["oven"]\nheat = own["heat"]', 2),
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [line])

    def test_its_own_option_a_shared_one_and_the_key_of_another_object_are_no_finding(self) -> None:
        for code in ('options["coins"]', 'options["loaves"]', 'tray["heat"]', 'options["heat"] = 3', 'print("heat")'):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])

    def test_only_the_code_of_a_feature_is_judged(self) -> None:
        code = 'heat = options["heat"]'
        for place in ("features/oven/fire.py", "content/skills/bake/scripts/bake.py", "features/loose.py"):
            with self.subTest(place=place):
                self.assertEqual(lines_of(code, place), [])


if __name__ == "__main__":
    unittest.main()
