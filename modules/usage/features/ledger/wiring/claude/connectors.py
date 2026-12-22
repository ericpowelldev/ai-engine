"""Connectors file of the feature `ledger` for Claude: the read connector that hands the collector's hooks."""

# IMPORTS ---------------------------------------------------------------- #

from . import usage_hooks

# CONSTANTS ---------------------------------------------------------------- #

READ = [usage_hooks.hand_usage_hooks]
