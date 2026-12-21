"""Connectors file of the wiring for every brand: the last connector that writes the parts file of the status line."""

# IMPORTS ---------------------------------------------------------------- #

from . import status_parts

# CONSTANTS ---------------------------------------------------------------- #

LAST = [status_parts.write_status_parts]
