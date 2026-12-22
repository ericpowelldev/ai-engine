"""Connectors file of the feature `reminder` for every brand: hands the part `swap day` of the orientation report, a reminder of the swap day's order."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_text_part

# CONSTANTS ---------------------------------------------------------------- #

PART_NAME = "swap day"
PART_TEXT = "Swap day: set up one table per plant family, greet each member at the door, and count the packets that leave each table."

# CORE - HAND PHASE ---------------------------------------------------------------- #


def hand_swap_day_part(context) -> None:
    """Hand the part for the orientation report that reminds a session of the swap day's order."""
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part(PART_NAME, PART_TEXT))


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_swap_day_part]
