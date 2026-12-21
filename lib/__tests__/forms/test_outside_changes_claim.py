"""Tests of the outside changes claim form."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.forms.outside_changes_claim import build_path_claim, build_pattern_claim, claim_covers, outside_changes_claim_problem

# CORE - OUTSIDE CHANGES CLAIM TESTS ---------------------------------------------------------------- #


class OutsideChangesClaimTest(unittest.TestCase):
    def test_a_claim_has_one_place_inside_the_wired_folder(self) -> None:
        self.assertIsNone(outside_changes_claim_problem(build_path_claim("values/state.json")))
        self.assertIsNone(outside_changes_claim_problem(build_pattern_claim("logs/*.json")))
        for value in ({"path": "a", "pattern": "b"}, {}, {"path": ""}, {"path": "/abs"}, {"pattern": "../up/*"}, "a"):
            with self.subTest(value=value):
                self.assertIsNotNone(outside_changes_claim_problem(value))

    def test_a_path_covers_its_file_and_a_pattern_its_matches(self) -> None:
        self.assertTrue(claim_covers(build_path_claim("values/state.json"), "values/state.json"))
        self.assertFalse(claim_covers(build_path_claim("values/state.json"), "values/other.json"))
        self.assertTrue(claim_covers(build_pattern_claim("logs/*.json"), "logs/deep/day.json"))
        self.assertFalse(claim_covers(build_pattern_claim("logs/*.json"), "logs/day.txt"))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
