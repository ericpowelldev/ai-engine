"""The table of a module's options with their defaults, as the block between two marker lines of a README."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from typing import Any, List, Tuple

# TYPES ---------------------------------------------------------------- #


class OptionsTableError(ValueError):
    """A README whose marker lines of the options table are missing, repeated, or out of order."""


# CONSTANTS ---------------------------------------------------------------- #

START_LINE = "<!-- generated: options -->"
END_LINE = "<!-- /generated -->"
NO_OPTIONS_TEXT = "This module has no options."

# HELPERS ---------------------------------------------------------------- #


def _table_cell(value: Any) -> str:
    """Render a default as JSON in a code span, with the table's column mark escaped."""
    return "`" + json.dumps(value, ensure_ascii=False).replace("|", "\\|") + "`"


def _render_body(options: dict) -> str:
    """Render the table of options, or the sentence that there are none."""
    rows = option_rows(options)
    if not rows:
        return NO_OPTIONS_TEXT
    lines = ["| Option | Default |", "|---|---|"]
    lines.extend(f"| `{name}` | {_table_cell(value)} |" for name, value in rows)
    return "\n".join(lines)


# CORE - OPTIONS TABLE ---------------------------------------------------------------- #


def option_rows(options: dict, prefix: str = "") -> List[Tuple[str, Any]]:
    """List each option as its dotted name and its default: a non-empty object is walked, and anything else, an empty object or a list included, is one option."""
    rows: List[Tuple[str, Any]] = []
    for key, value in options.items():
        name = f"{prefix}{key}"
        if isinstance(value, dict) and value:
            rows.extend(option_rows(value, f"{name}."))
        else:
            rows.append((name, value))
    return rows


def render_options_table(options: dict) -> str:
    """Render the generated block: the two marker lines around the table."""
    return f"{START_LINE}\n\n{_render_body(options)}\n\n{END_LINE}"


def replace_options_table(readme: str, options: dict) -> str:
    """Give the README's text with the block between its marker lines replaced by the current table, raising OptionsTableError when the lines are not there once each and in order."""
    lines = readme.split("\n")
    starts = [number for number, line in enumerate(lines) if line == START_LINE]
    ends = [number for number, line in enumerate(lines) if line == END_LINE]
    if len(starts) != 1 or len(ends) != 1:
        raise OptionsTableError(f"the README must hold the lines {START_LINE} and {END_LINE} once each, each alone on its line")
    if ends[0] <= starts[0]:
        raise OptionsTableError(f"the line {START_LINE} must come before the line {END_LINE}")
    return "\n".join(lines[: starts[0]] + render_options_table(options).split("\n") + lines[ends[0] + 1 :])
