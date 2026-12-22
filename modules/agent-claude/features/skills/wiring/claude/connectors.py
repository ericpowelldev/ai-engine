"""Connectors file of the skills for Claude: their files, their names in a text, and the claims of the places in the skills folder where Claude writes files by itself."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, build_pattern_claim

from .skill_files import write_skills
from .skill_references import fill_skill_names

# CONSTANTS ---------------------------------------------------------------- #

# The skills that Claude removed, and its record of the skills synced from the account.
CLAIMED_PATTERNS = ("skills/.trash/*", "skills/synced/*")

# CORE - CLAIMED PLACES ---------------------------------------------------------------- #


def hand_claimed_places(context) -> None:
    """Hand a claim for each place where Claude writes files inside the wired folder, so that no change there is reported as one from outside."""
    for pattern in CLAIMED_PATTERNS:
        context.handoffs.hand(OUTSIDE_CHANGES_CLAIM, build_pattern_claim(pattern))


HAND = [hand_claimed_places]
WRITE = [write_skills]
CONTENT_STEPS = [fill_skill_names]
