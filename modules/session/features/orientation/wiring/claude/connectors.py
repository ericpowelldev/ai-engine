"""Connectors file of the feature `orientation` for Claude: the hand connectors of the hook at the start of a session, while the feature `values` is off, and of the instruction file of a project."""

# IMPORTS ---------------------------------------------------------------- #

from ....values.wiring.claude import session_start_hook
from . import instruction_file

# CONSTANTS ---------------------------------------------------------------- #

HAND = [session_start_hook.hand_session_start_without_values, instruction_file.hand_instruction_files]
