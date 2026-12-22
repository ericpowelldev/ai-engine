"""Connectors file of the fixture module shop-extra for every brand: it hands one skill that only the architect starts."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.skill import SKILL, TRIGGERED_BY_ARCHITECT, build_skill

# CORE - HAND ---------------------------------------------------------------- #


def hand_opening(context):
    """Hand the skill that opens the shop."""
    context.handoffs.hand(SKILL, build_skill("open-shop", "Open the shop in the morning.", "Unlock the door and switch on the lights.", triggered_by=TRIGGERED_BY_ARCHITECT))


HAND = [hand_opening]
