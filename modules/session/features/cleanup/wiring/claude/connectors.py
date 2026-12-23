"""Connectors file of the feature `cleanup` for Claude: the hand connector of the hook at the start of a session, while the feature `values` is off."""

# IMPORTS ---------------------------------------------------------------- #

from ....values.wiring.claude import session_start_hook

# CONSTANTS ---------------------------------------------------------------- #

HAND = [session_start_hook.hand_session_start_for_cleanup]
