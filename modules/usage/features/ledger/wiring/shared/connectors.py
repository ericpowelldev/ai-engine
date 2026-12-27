"""Connectors file of the feature `ledger` for every brand: the read connector of the usage settings file, and the part `usage` of the orientation report, which runs the script that names a failure of the collector."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, build_script_part

from . import usage_settings_file

# CONSTANTS ---------------------------------------------------------------- #

PART_NAME = "usage"
SCRIPT_NAME = "collector-failure"

# CORE - HAND PHASE ---------------------------------------------------------------- #


def hand_usage_part(context) -> None:
    """Hand the part for the orientation report that prints a line while a failure of the collector is recorded."""
    context.handoffs.hand(ORIENTATION_REPORT_PART, build_script_part(PART_NAME, context.module_folder, SCRIPT_NAME))


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_usage_part]
READ = [usage_settings_file.write_usage_settings]
