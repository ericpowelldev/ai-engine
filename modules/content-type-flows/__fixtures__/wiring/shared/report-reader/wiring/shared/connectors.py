"""Connectors file of a fixture module that reads the handed parts of the orientation report and writes them into the wired folder as one data file."""

# IMPORTS ---------------------------------------------------------------- #

import json

from lib.forms.handed import handed_forms
from lib.forms.orientation_report_part import ORIENTATION_REPORT_PART, orientation_report_part_problem

# CONSTANTS ---------------------------------------------------------------- #

PARTS_FILE = "report-parts.json"

# CORE - WRITE CONNECTOR ---------------------------------------------------------------- #


def write_parts(context) -> None:
    """Write every handed part of the orientation report, in the order handed, with a problem for each value not in the form."""
    parts, problems = handed_forms(context.handoffs, ORIENTATION_REPORT_PART, orientation_report_part_problem)
    context.writer.write(PARTS_FILE, json.dumps({"parts": parts, "problems": problems}, indent=2) + "\n")


WRITE = [write_parts]
