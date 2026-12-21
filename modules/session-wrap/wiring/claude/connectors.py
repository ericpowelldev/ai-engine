"""Connectors file of session-wrap for Claude: the read connector of the cold wrap's hook, which runs after every module has handed its forms."""

# IMPORTS ---------------------------------------------------------------- #

from . import cold_wrap_hook

# CONSTANTS ---------------------------------------------------------------- #

READ = [cold_wrap_hook.hand_cold_wrap_hook]
