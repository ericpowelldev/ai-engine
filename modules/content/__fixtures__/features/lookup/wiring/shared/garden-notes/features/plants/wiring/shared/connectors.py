"""Connectors file of a fixture module that hands one skill."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.skill import SKILL, build_skill

# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_watering(context) -> None:
    """Hand the skill of watering the beds."""
    context.handoffs.hand(SKILL, build_skill("water-beds", "Water each raised bed in the morning.", "Water each bed until the soil is dark, then note the day."))


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_watering]
