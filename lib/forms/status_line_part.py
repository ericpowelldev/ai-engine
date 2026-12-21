"""The form of a part for the status line: a named group, shown from the output of a shell command."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Optional

from lib.forms.handed import text_fields_problem

# CONSTANTS ---------------------------------------------------------------- #

STATUS_LINE_PART = "status_line_part"
STATUS_LINE_PART_FIELDS = ("name", "command")

# CORE - STATUS LINE PARTS ---------------------------------------------------------------- #


def build_status_line_part(name: str, command: str) -> dict:
    """Build a part for the status line."""
    return {"name": name, "command": command}


def status_line_part_problem(value: Any) -> Optional[str]:
    """Return what is wrong with a part for the status line, or None."""
    return text_fields_problem(value, STATUS_LINE_PART_FIELDS)
