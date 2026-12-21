"""Connectors file of project-atlas for every brand: hands the part `atlas` of the orientation report, which runs the atlas script in the folder the session starts in, its working folder."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part

# CONSTANTS ---------------------------------------------------------------- #

PART_NAME = "atlas"
SCRIPT_NAME = "atlas"
# The action of the script that prints the status of the folder given when it is an atlas, and nothing for any other.
SCRIPT_ARGUMENTS = ("orientation",)

# CORE - HAND PHASE ---------------------------------------------------------------- #


def hand_atlas_part(context) -> None:
    """Hand the part for the orientation report that prints the status of the atlas a session starts in."""
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_script_part(PART_NAME, context.module_folder, SCRIPT_NAME, SCRIPT_ARGUMENTS))


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_atlas_part]
