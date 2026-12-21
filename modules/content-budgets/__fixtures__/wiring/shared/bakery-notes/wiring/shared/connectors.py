"""Connectors file of a fixture module: it hands two procedures and one piece of the always-on text of its own content-type."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.always_on_text import ALWAYS_ON_TEXT
from lib.forms.procedure import PROCEDURE

# CONSTANTS ---------------------------------------------------------------- #

CLOSE_TILL = {
    "name": "close-till",
    "description": "Close the till at the end of the day.",
    "started_by": "both",
    "body": "Count the till, compare it with the day's sales, and report the difference.",
}
OPEN_TILL = {
    "name": "open-till",
    "description": "Open.",
    "started_by": "both",
    "body": "Count the float, write it in the book, and unlock the drawer for the day.",
}
GREETING = {"text": "Greet each guest by name.", "place": 10, "content_type": "notes"}

# CORE - NOTES ---------------------------------------------------------------- #


def hand_notes(context) -> None:
    """Hand the two procedures and the greeting."""
    for procedure in (CLOSE_TILL, OPEN_TILL):
        context.handoffs.hand(PROCEDURE, dict(procedure))
    context.handoffs.hand(ALWAYS_ON_TEXT, dict(GREETING))


HAND = [hand_notes]
