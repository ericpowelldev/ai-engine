"""A fixture script of a part that fails: one line on stderr, and exit code 3."""

# IMPORTS ---------------------------------------------------------------- #

import sys

# CONSTANTS ---------------------------------------------------------------- #

FAILURE_LINE = "the oven is cold"
EXIT_CODE = 3

# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    print(FAILURE_LINE, file=sys.stderr)
    raise SystemExit(EXIT_CODE)
