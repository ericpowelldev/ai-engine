"""Test of the claimed places of Claude: each handed claim is in the form, and the claims cover the files Claude writes by itself and no wired skill."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import wiring_file
from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, claim_covers, outside_changes_claim_problem

from .....wiring_test_kit import BRAND, MODULE_FOLDER

# CORE - TESTS ---------------------------------------------------------------- #


class ClaimedPlacesTest(unittest.TestCase):
    def test_the_claims_are_in_the_form_and_cover_only_the_places_claude_writes(self) -> None:
        handed = []
        context = SimpleNamespace(handoffs=SimpleNamespace(hand=lambda name, value: handed.append((name, value))))
        wiring_file(MODULE_FOLDER, "skills", BRAND, "connectors").hand_claimed_places(context)
        self.assertTrue(handed)
        self.assertEqual({name for name, _value in handed}, {OUTSIDE_CHANGES_CLAIM})
        claims = [value for _name, value in handed]
        self.assertEqual([outside_changes_claim_problem(claim) for claim in claims], [None] * len(claims))
        for path in ("skills/.trash/old/SKILL.md", "skills/synced/state.json"):
            self.assertTrue(any(claim_covers(claim, path) for claim in claims), path)
        self.assertFalse(any(claim_covers(claim, "skills/water-beds/SKILL.md") for claim in claims))


if __name__ == "__main__":
    unittest.main()
