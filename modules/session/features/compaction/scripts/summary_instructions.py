"""summary_instructions.py: print the instructions for the summary of a compaction, so that open decisions and the state of the work survive it.

It reads no argument and no input, and always exits 0.

Usage: engine.py run <module path> summary-instructions
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

# CONSTANTS ---------------------------------------------------------------- #

SUMMARY_INSTRUCTIONS = """In the summary, keep each of these that the session has:

- each decision that waits for the architect, with its options and the default;
- what the architect settled that no file has yet;
- the step in progress, the next one, and what waits on it;
- each claim that is not verified yet;
- each worker and program that still runs, with its identifier.

Where the architect gave instructions of their own for this compaction and these disagree with them, follow the architect's."""

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> int:
    """Print the instructions and give the exit code, which is 0 even when they cannot be printed."""
    try:
        print(SUMMARY_INSTRUCTIONS, flush=True)
    except (OSError, ValueError):
        pass
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
