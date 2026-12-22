"""A fixture check: every label it is given lacks a year."""

# IMPORTS ---------------------------------------------------------------- #

import sys

print("The label has no year.", file=sys.stderr)
raise SystemExit(2)
