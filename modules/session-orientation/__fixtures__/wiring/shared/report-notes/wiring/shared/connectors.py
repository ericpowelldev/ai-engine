"""Connectors file of a fixture module that hands parts for the orientation report: a text, an empty text, a script with arguments, a script that fails, and a value that is no part."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part, build_text_part

# CONSTANTS ---------------------------------------------------------------- #

NOTES_TEXT = "Bake at dawn."
GREET_ARGUMENTS = ("--tone", "warm")
NOT_A_PART = {"name": "loose"}

# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_parts(context) -> None:
    """Hand each part in the order the report shows them."""
    for part in (
        build_text_part("notes", NOTES_TEXT),
        build_text_part("empty", ""),
        build_script_part("greeting", context.module_folder, "greet", GREET_ARGUMENTS),
        build_script_part("broken", context.module_folder, "fails"),
        NOT_A_PART,
    ):
        context.handoffs.hand(ORIENTATION_REPORT_PART, part)


HAND = [hand_parts]
