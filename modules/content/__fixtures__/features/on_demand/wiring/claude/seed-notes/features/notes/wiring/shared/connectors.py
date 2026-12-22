"""Connectors file of a fixture module that hands three skills: one with file patterns, one without, and one with file patterns that the architect alone starts."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.skill import SKILL, build_skill

# CONSTANTS ---------------------------------------------------------------- #

CATALOGUING_PATTERNS = ("catalogue/**/*.csv",)

# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_skills(context) -> None:
    """Hand the notes on cataloguing, loaded for the files of the catalogue, the notes on swap days, loaded by their description alone, and the notes on lending, which only the architect starts."""
    context.handoffs.hand(SKILL, build_skill("cataloguing", "How returned seeds are catalogued.", "Write the variety on every packet.", filetypes=CATALOGUING_PATTERNS))
    context.handoffs.hand(SKILL, build_skill("swap-days", "How a swap day runs.", "Set the tables by variety."))
    context.handoffs.hand(SKILL, build_skill("lending", "How seeds are lent.", "Note the loan.", triggered_by="architect", filetypes=CATALOGUING_PATTERNS))


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_skills]
