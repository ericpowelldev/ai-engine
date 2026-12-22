"""Connectors file of the feature `values` for Claude: the hand connector of the hook at the start of a session."""

# IMPORTS ---------------------------------------------------------------- #

from . import session_start_hook

# CONSTANTS ---------------------------------------------------------------- #

HAND = [session_start_hook.hand_session_start]
"""Hand connector: hands to Claude's settings file the hook at the start of a session, which runs this module's script `session-start`."""
