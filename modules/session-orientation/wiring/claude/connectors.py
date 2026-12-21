"""Connectors file of the wiring for Claude: the hand connectors of the hook at the start of a session and of the instruction file of a project."""

# IMPORTS ---------------------------------------------------------------- #

from . import session_start_hook

# CONSTANTS ---------------------------------------------------------------- #

HAND = [session_start_hook.hand_session_start, session_start_hook.hand_instruction_files]
