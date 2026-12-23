"""Connectors file of the feature `reminders` for Claude: the hand connector of the hook that adds the note to a prompt."""

# IMPORTS ---------------------------------------------------------------- #

from . import reminder_hook

# CONSTANTS ---------------------------------------------------------------- #

HAND = [reminder_hook.hand_reminder_hook]
