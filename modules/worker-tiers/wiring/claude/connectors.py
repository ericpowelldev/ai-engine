"""Connectors file of worker-tiers for Claude: the write connector of the workers' definition files."""

# IMPORTS ---------------------------------------------------------------- #

from . import worker_definitions

# CONSTANTS ---------------------------------------------------------------- #

WRITE = [worker_definitions.write_worker_definitions]
