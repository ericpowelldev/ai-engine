"""status_adapter.py: print the status line of a Claude session from Claude's input and the parts file of the wired folder.

Claude's input, a JSON object, arrives on standard input: the folder the session works in, the model with its effort level, and the session's identifier are read from it, and each handed group's command receives it as it is. The groups share one line when the terminal is wide enough, the width being `COLUMNS` less the columns that Claude keeps beside the status line. Input that is no JSON object shows the handed groups only, and nothing but a line of groups is ever printed.

Usage: run.sh run --wired <wired folder> <entry name> status-line <parts file>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence

# CONSTANTS ---------------------------------------------------------------- #

STATUS_FOLDER = Path(__file__).resolve().parents[2] / "utils" / "status"

# The columns of the terminal that Claude keeps for the spacing beside the status line.
SIDE_SPACING_COLUMNS = 4
COLUMNS_VARIABLE = "COLUMNS"

# HELPERS ---------------------------------------------------------------- #


def status_file(name: str):
    """Import a file of the script folder, whose files import each other by name."""
    if str(STATUS_FOLDER) not in sys.path:
        sys.path.insert(0, str(STATUS_FOLDER))
    return importlib.import_module(name)


def input_object(text: str) -> Dict[str, Any]:
    """Give the object that Claude's input holds, or an empty one when it holds none."""
    try:
        value = json.loads(text)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def field_text(data: Mapping[str, Any], *path: str) -> str:
    """Give the text at a path of keys, or an empty text when the path is missing or holds no text."""
    value: Any = data
    for key in path:
        value = value.get(key) if isinstance(value, dict) else None
    return value if isinstance(value, str) else ""


def line_width(environ: Mapping[str, str]) -> Optional[int]:
    """Give the widest line that the terminal shows whole beside Claude's spacing, or None when the terminal's width is unknown."""
    columns = environ.get(COLUMNS_VARIABLE, "")
    if not columns.isdigit() or int(columns) <= SIDE_SPACING_COLUMNS:
        return None
    return int(columns) - SIDE_SPACING_COLUMNS


def status_facts(status_line, data: Mapping[str, Any]):
    """Give what Claude's input tells of the session, in the neutral form of the status line."""
    return status_line.StatusFacts(
        folder=field_text(data, "workspace", "current_dir") or field_text(data, "cwd"),
        model=field_text(data, "model", "display_name"),
        effort=field_text(data, "effort", "level"),
        session_id=field_text(data, "session_id"),
    )


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, agent_input: Optional[str] = None) -> int:
    """Print the status line for Claude's input, and give 0."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    agent_input = sys.stdin.read() if agent_input is None else agent_input
    if not arguments:
        return 0
    status_line = status_file("status_line")
    parts = status_file("status_parts_file").read_parts(Path(arguments[0]))
    lines = status_line.status_lines(status_facts(status_line, input_object(agent_input)), agent_input, parts, line_width(environ), environ)
    if lines:
        print("\n".join(lines))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
