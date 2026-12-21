"""Connectors file of worker-limits for Claude: the read connector that hands the hooks of the limits."""

# IMPORTS ---------------------------------------------------------------- #

from . import limit_hooks

# CONSTANTS ---------------------------------------------------------------- #

READ = [limit_hooks.hand_limit_hooks]
