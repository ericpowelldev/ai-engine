"""Test of the claimed places of Claude: each handed claim is in the form, and the claims cover the files Claude writes by itself and no wired skill."""

# IMPORTS ---------------------------------------------------------------- #

import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, claim_covers, outside_changes_claim_problem

# CONSTANTS ---------------------------------------------------------------- #

CLAIMED_PLACES_FILE = Path(__file__).resolve().parents[3] / "wiring" / "claude" / "claimed_places.py"

# HELPERS ---------------------------------------------------------------- #


def load_claimed_places():
    """Import the connector's file by its path, writing no bytecode beside it."""
    spec = importlib.util.spec_from_file_location("outside_changes_claimed_places", CLAIMED_PLACES_FILE)
    loaded = importlib.util.module_from_spec(spec)
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = writes_bytecode
    return loaded


# CORE - TESTS ---------------------------------------------------------------- #


class ClaimedPlacesTest(unittest.TestCase):
    def test_the_claims_are_in_the_form_and_cover_only_the_places_claude_writes(self) -> None:
        handed = []
        context = SimpleNamespace(handoffs=SimpleNamespace(hand=lambda name, value: handed.append((name, value))))
        load_claimed_places().hand_claimed_places(context)
        self.assertTrue(handed)
        self.assertEqual({name for name, _value in handed}, {OUTSIDE_CHANGES_CLAIM})
        claims = [value for _name, value in handed]
        self.assertEqual([outside_changes_claim_problem(claim) for claim in claims], [None] * len(claims))
        for path in ("skills/.trash/old/SKILL.md", "skills/synced/state.json"):
            self.assertTrue(any(claim_covers(claim, path) for claim in claims), path)
        self.assertFalse(any(claim_covers(claim, "skills/water-beds/SKILL.md") for claim in claims))


if __name__ == "__main__":
    unittest.main()
