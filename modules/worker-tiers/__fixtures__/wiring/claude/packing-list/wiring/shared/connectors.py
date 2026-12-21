"""Connectors file of a fixture module: it hands two parts for a worker of two content-types, and a malformed one when its option asks for it."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.worker_part import WORKER_PART, build_worker_part

# CONSTANTS ---------------------------------------------------------------- #

NOTES_PART = build_worker_part("notes", "Pack the tent poles last.")
TERMS_PART = build_worker_part("terms", "- fly: the outer sheet of a tent.")
MALFORMED_PART = {"text": "A part with no content-type."}

# CORE - PARTS ---------------------------------------------------------------- #


def hand_parts(context) -> None:
    """Hand the two parts, and the malformed one between them when the option asks for it."""
    context.handoffs.hand(WORKER_PART, dict(NOTES_PART))
    if context.options.get("hand_malformed_part"):
        context.handoffs.hand(WORKER_PART, dict(MALFORMED_PART))
    context.handoffs.hand(WORKER_PART, dict(TERMS_PART))


HAND = [hand_parts]
