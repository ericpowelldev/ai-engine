"""Connectors file of the wiring for every brand: the last connector that writes the parts file of the orientation report."""

# IMPORTS ---------------------------------------------------------------- #

from . import report_parts

# CONSTANTS ---------------------------------------------------------------- #

LAST = [report_parts.write_report_parts]
