"""Connectors file of a fixture module: it claims one place of the wired folder, hands one claim that is not in the form, and writes two notes."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, build_pattern_claim

# CONSTANTS ---------------------------------------------------------------- #

CLAIMED_PATTERN = "notes/kept/*"
CLAIM_NOT_IN_FORM = {"path": "../notes.md"}
NOTES = {"notes/opening.md": "Open at eight.\n", "notes/closing.md": "Close at six.\n"}

# CORE - NOTES ---------------------------------------------------------------- #


def hand_claims(context) -> None:
    """Hand the claim of the kept notes, and a claim that leaves the wired folder."""
    context.handoffs.hand(OUTSIDE_CHANGES_CLAIM, build_pattern_claim(CLAIMED_PATTERN))
    context.handoffs.hand(OUTSIDE_CHANGES_CLAIM, dict(CLAIM_NOT_IN_FORM))


def write_notes(context) -> None:
    """Write each note into the wired folder."""
    for path, text in NOTES.items():
        context.writer.write(path, text)


HAND = [hand_claims]
WRITE = [write_notes]
