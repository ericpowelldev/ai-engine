"""Connectors file of the wiring for Claude: the hand connector of the hook at the start of a session."""

# IMPORTS ---------------------------------------------------------------- #

from . import session_start_hook

# CONSTANTS ---------------------------------------------------------------- #

HAND = [session_start_hook.hand_session_start]
