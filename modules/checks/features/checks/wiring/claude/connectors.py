"""Connectors file of the wiring for Claude: the read connector of the checks' hooks, which reads the place of the transcript reader that any module handed."""

# IMPORTS ---------------------------------------------------------------- #

from . import check_hooks

# CONSTANTS ---------------------------------------------------------------- #

READ = [check_hooks.hand_check_hooks]
