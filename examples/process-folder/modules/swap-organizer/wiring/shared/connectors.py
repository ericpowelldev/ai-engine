"""Connectors file of swap-organizer for every brand: hands the part `swap day` of the orientation report, a reminder of the swap day's order, and the status line part `tables`, and writes the module's own file `tables.json` into the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

import json

from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_text_part
from lib.forms.status_line_part import STATUS_LINE_PART, build_status_line_part
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

PART_NAME = "swap day"
PART_TEXT = "Swap day: set up one table per plant family, greet each member at the door, and count the packets that leave each table."
STATUS_PART_NAME = "tables"
TABLES_SCRIPT = "tables"
TABLES_FILE_NAME = "tables.json"
TABLES = ["beans", "greens", "herbs", "tomatoes"]

# HELPERS ---------------------------------------------------------------- #


def tables_file_path(context) -> str:
    """Give the path of the tables file in the wired folder, under the folder named for this module's entry."""
    return f"{context.module_key}/{TABLES_FILE_NAME}"


# CORE - HAND PHASE ---------------------------------------------------------------- #


def hand_swap_day_part(context) -> None:
    """Hand the part for the orientation report that reminds a session of the swap day's order."""
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_text_part(PART_NAME, PART_TEXT))


def hand_tables_status_part(context) -> None:
    """Hand the part for the status line, whose command runs the script `tables` on the tables file."""
    tables_file = context.writer.wired_folder / tables_file_path(context)
    command = run_line(context.places.engine_root, context.writer.wired_folder, context.module_folder, TABLES_SCRIPT, [str(tables_file)])
    context.handoffs.hand(STATUS_LINE_PART, build_status_line_part(STATUS_PART_NAME, command))


# CORE - WRITE PHASE ---------------------------------------------------------------- #


def write_tables_file(context) -> None:
    """Write the file that lists the swap tables, one per plant family."""
    context.writer.write(tables_file_path(context), json.dumps({"tables": TABLES}, indent=2) + "\n")


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_swap_day_part, hand_tables_status_part]
WRITE = [write_tables_file]
