"""Connectors file of worker-controls for Claude: the read connector that hands the hooks of the limits, and the write connector of the workers' definition files."""

# IMPORTS ---------------------------------------------------------------- #

from . import limit_hooks, worker_definitions

# CONSTANTS ---------------------------------------------------------------- #

READ = [limit_hooks.hand_limit_hooks]
WRITE = [worker_definitions.write_worker_definitions]
