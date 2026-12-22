"""Connectors file of a fixture module that is a status line of its own: it writes the command of each handed part to a file of the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

import json

from lib.forms.handed import handed_forms
from lib.forms.status_line_part import STATUS_LINE_PART, status_line_part_problem

# CONSTANTS ---------------------------------------------------------------- #

COMMANDS_FILE = "crumb-line.json"

# CORE - LAST CONNECTOR ---------------------------------------------------------------- #


def write_commands(context) -> None:
    """Write the commands of the handed parts, by name."""
    parts, _problems = handed_forms(context.handoffs, STATUS_LINE_PART, status_line_part_problem)
    context.writer.write(COMMANDS_FILE, json.dumps({part["name"]: part["command"] for part in parts}))


LAST = [write_commands]
