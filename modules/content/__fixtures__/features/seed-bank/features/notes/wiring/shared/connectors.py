"""Connectors file of a fixture module that hands one piece of the always-on text."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text

# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_greeting(context) -> None:
    """Hand a greeting that sits between the instructions and the activities."""
    context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text("Greet each member.", 10))


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_greeting]
