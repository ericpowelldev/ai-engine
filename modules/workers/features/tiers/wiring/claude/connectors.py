"""Connectors file of the tiers for Claude: the last connector of the workers' definition files."""

# IMPORTS ---------------------------------------------------------------- #

from . import worker_definitions

# CONSTANTS ---------------------------------------------------------------- #

LAST = [worker_definitions.write_worker_definitions]
