"""What the engine's scripts share in their output: the exit codes, and a line on stderr named by its script."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys

# CONSTANTS ---------------------------------------------------------------- #

FAILURE_EXIT_CODE = 1
USAGE_EXIT_CODE = 2
# The code of `run.sh` when a script cannot be found or started. No caller reads it as an answer, so a script's own exit 2 stays the only one that an agent can read as a block. `run.sh` states the same value, since it must exit before Python is found.
START_FAILURE_EXIT_CODE = 4

# CORE - OUTPUT ---------------------------------------------------------------- #


def say(script_name: str, line: str) -> None:
    """Print one line of a script on stderr, named by the script, so that stdout holds only the script's result."""
    print(f"{script_name}: {line}", file=sys.stderr)
