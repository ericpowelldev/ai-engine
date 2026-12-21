"""Connectors file of session-usage for Claude: the hand connector of the status line's part `usage`, and the read connector that hands the collector's hooks."""

# IMPORTS ---------------------------------------------------------------- #

from . import usage_hooks, usage_part

# CONSTANTS ---------------------------------------------------------------- #

HAND = [usage_part.hand_usage_part]
READ = [usage_hooks.hand_usage_hooks]
