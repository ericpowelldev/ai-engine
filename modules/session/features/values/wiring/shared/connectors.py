"""Connectors file of the feature `values` for every brand: hands the part `values` of the orientation report, which prints every value of the session as `name: value` lines, and nothing when the session has none."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part

# CONSTANTS ---------------------------------------------------------------- #

PART_NAME = "values"
SCRIPT_NAME = "get"

# CORE - HAND PHASE ---------------------------------------------------------------- #


def hand_values_part(context) -> None:
    """Hand the part for the orientation report that prints every value of the session."""
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_script_part(PART_NAME, context.module_folder, SCRIPT_NAME))


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_values_part]
