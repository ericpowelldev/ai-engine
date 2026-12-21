"""The input of a Claude hook: its JSON on standard input, and the fields of it that loading on demand reads."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Mapping, Optional

# CONSTANTS ---------------------------------------------------------------- #

# The folder of the project that Claude sets for a hook; the event's `cwd` stands in when it is unset.
PROJECT_FOLDER_VARIABLE = "CLAUDE_PROJECT_DIR"

# The fields of a tool's input that name a written file, in the order they are read.
FILE_KEYS = ("file_path", "notebook_path")

# CORE - EVENT INPUT ---------------------------------------------------------------- #


def read_event(event_text: Optional[str] = None) -> dict:
    """Read the hook's JSON from standard input, or the text given, as an object, empty when it is no JSON object."""
    try:
        event = json.loads(sys.stdin.read() if event_text is None else event_text)
    except ValueError:
        return {}
    return event if isinstance(event, dict) else {}


def text_field(values: Mapping, key: str) -> str:
    """Give a field that is a text, or an empty text."""
    value = values.get(key)
    return value if isinstance(value, str) else ""


def tool_input(event: Mapping) -> dict:
    """Give the input of the tool that the event is about, empty when it has none."""
    found = event.get("tool_input")
    return found if isinstance(found, dict) else {}


def is_workers_call(event: Mapping) -> bool:
    """Tell whether the event comes from a worker's call, which loading on demand leaves alone."""
    return bool(text_field(event, "agent_id"))


def session_id(event: Mapping) -> str:
    """Give the session's identifier of the event."""
    return text_field(event, "session_id")


def written_file(event: Mapping) -> str:
    """Give the path of the file that a write tool writes, or empty."""
    values = tool_input(event)
    return next((text_field(values, key) for key in FILE_KEYS if text_field(values, key)), "")


def loaded_name(event: Mapping) -> str:
    """Give the name of the skill that a tool loaded, or of the command that a prompt expanded, or empty."""
    return text_field(tool_input(event), "skill") or text_field(event, "command_name")


def base_folder(event: Mapping, environ: Mapping[str, str]) -> str:
    """Give the folder that a written file's path is taken relative to: the project's folder, else the event's working folder."""
    return environ.get(PROJECT_FOLDER_VARIABLE, "") or text_field(event, "cwd")


def start_source(event: Mapping) -> str:
    """Give how the session started: `startup`, `resume`, `clear`, or `compact`."""
    return text_field(event, "source")


def add_utils_folder() -> None:
    """Put the module's neutral scripts of loading on demand on the path of a script of this folder."""
    folder = str(Path(__file__).resolve().parents[2] / "utils" / "loading")
    if folder not in sys.path:
        sys.path.insert(0, folder)
