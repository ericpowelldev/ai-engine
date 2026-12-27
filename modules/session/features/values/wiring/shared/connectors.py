"""Connectors file of the feature `values` for every brand: hands two parts of the orientation report. `values` prints every value of the session as `name: value` lines, and `session notes` the open notes of this session or of an earlier one in the same folder. Each prints nothing when there is none."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part

# CONSTANTS ---------------------------------------------------------------- #

PART_NAME = "values"
SCRIPT_NAME = "get"

NOTES_PART_NAME = "session notes"
NOTES_SCRIPT_NAME = "notes"
SHOW_ACTION = "show"

# CORE - HAND PHASE ---------------------------------------------------------------- #


def hand_values_part(context) -> None:
    """Hand the part for the orientation report that prints every value of the session."""
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_script_part(PART_NAME, context.module_folder, SCRIPT_NAME))


def hand_notes_part(context) -> None:
    """Hand the part for the orientation report that prints the open notes."""
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_script_part(NOTES_PART_NAME, context.module_folder, NOTES_SCRIPT_NAME, [SHOW_ACTION]))


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_values_part, hand_notes_part]
