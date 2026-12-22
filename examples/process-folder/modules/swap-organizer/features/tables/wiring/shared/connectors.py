"""Connectors file of the feature `tables` for every brand: hands the status line part `tables`, and writes the module's own file `tables.json` into the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

import json

from lib.forms.status_line_part import STATUS_LINE_PART, build_status_line_part
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

STATUS_PART_NAME = "tables"
TABLES_SCRIPT = "tables"
TABLES_FILE_NAME = "tables.json"
TABLES = ["beans", "greens", "herbs", "tomatoes"]

# HELPERS ---------------------------------------------------------------- #


def tables_file_path(context) -> str:
    """Give the path of the tables file in the wired folder, in this module's folder there."""
    return context.places.wired_module_file(context.module_key, TABLES_FILE_NAME)


# CORE - HAND PHASE ---------------------------------------------------------------- #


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

HAND = [hand_tables_status_part]
WRITE = [write_tables_file]
