"""Connectors file of the fixture module for the brand Claude: it hands one settings entry."""

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_HANDOFF = "claude_settings"
SETTINGS_ENTRY = {"settings": {"env": {"KITCHEN": "open"}}}

# CORE - SETTINGS HANDOFF ---------------------------------------------------------------- #


def hand_settings(context):
    """Hand the kitchen's settings entry."""
    context.handoffs.hand(SETTINGS_HANDOFF, SETTINGS_ENTRY)


HAND = [hand_settings]
