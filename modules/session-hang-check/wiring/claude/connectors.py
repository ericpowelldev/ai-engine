"""Connectors file of session-hang-check for Claude: the read connector of the hang check's hooks, which runs after every module has handed its forms."""

# IMPORTS ---------------------------------------------------------------- #

from . import hang_hooks

# CONSTANTS ---------------------------------------------------------------- #

READ = [hang_hooks.hand_hang_hooks]
