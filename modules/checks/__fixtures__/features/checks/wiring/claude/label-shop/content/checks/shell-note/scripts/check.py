"""A fixture check of a shell command: it always has a note."""

# IMPORTS ---------------------------------------------------------------- #

import sys

print("Mind the command.", file=sys.stderr)
raise SystemExit(2)
