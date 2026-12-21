"""Hand connector of the claimed places of Claude: the places inside a wired folder where Claude writes files by itself, so that they are never reported as changed outside the wiring."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, build_pattern_claim

# CONSTANTS ---------------------------------------------------------------- #

# The skills that Claude removed, and its record of the skills synced from the account.
CLAIMED_PATTERNS = ("skills/.trash/*", "skills/synced/*")

# CORE - CLAIMED PLACES ---------------------------------------------------------------- #


def hand_claimed_places(context) -> None:
    """Hand a claim for each place where Claude writes files inside the wired folder."""
    for pattern in CLAIMED_PATTERNS:
        context.handoffs.hand(OUTSIDE_CHANGES_CLAIM, build_pattern_claim(pattern))
