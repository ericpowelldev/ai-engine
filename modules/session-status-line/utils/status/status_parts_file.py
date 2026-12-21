"""The parts file of the status line in the wired folder: its path, its text, and reading it back. The wiring writes it, and the status line's script reads it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class StatusParts:
    """What the wiring settled for the status line: the groups to show in order, each a name with a command when a module handed it, and the session's wired folder and brand, which a group's command finds in its environment."""

    groups: List[Dict[str, str]] = field(default_factory=list)
    wired_folder: str = ""
    brand: str = ""


# CONSTANTS ---------------------------------------------------------------- #

# The parts file, under a folder named for this module's entry in the wired folder.
PARTS_FILE_NAME = "status-line.json"

# HELPERS ---------------------------------------------------------------- #


def _is_group(value: Any) -> bool:
    """Tell whether a value is a group: an object with a text name, and a text command when it has one."""
    return isinstance(value, dict) and isinstance(value.get("name"), str) and isinstance(value.get("command", ""), str)


def _text(data: Dict[str, Any], key: str) -> str:
    """Give a text field of the data, or an empty text."""
    value = data.get(key)
    return value if isinstance(value, str) else ""


# CORE - PARTS FILE ---------------------------------------------------------------- #


def parts_file_path(entry_name: str) -> str:
    """Give the path of the parts file relative to the wired folder."""
    return f"{entry_name}/{PARTS_FILE_NAME}"


def render_parts(status_parts: StatusParts) -> str:
    """Give the text of the parts file."""
    data = {"groups": status_parts.groups, "wired_folder": status_parts.wired_folder, "brand": status_parts.brand}
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def read_parts(path: Path) -> StatusParts:
    """Read the parts file, giving no group when it is missing or unusable, so that the status line never shows an error. A group of the wrong form is left out."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return StatusParts()
    if not isinstance(data, dict):
        return StatusParts()
    groups = data.get("groups")
    kept = [dict(group) for group in groups if _is_group(group)] if isinstance(groups, list) else []
    return StatusParts(kept, _text(data, "wired_folder"), _text(data, "brand"))
