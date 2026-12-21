"""The definitions file of a wired folder: its path under the folder named for the module's entry, and reading it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

# CONSTANTS ---------------------------------------------------------------- #

DEFINITIONS_FILE_NAME = "definitions.json"
DEFINITION_KEYS = ("content_type", "name", "module", "fields")

# HELPERS ---------------------------------------------------------------- #


def _is_definition(value: object) -> bool:
    """Tell whether a value is one definition: an object with every key, its fields an object."""
    return isinstance(value, dict) and all(key in value for key in DEFINITION_KEYS) and isinstance(value["fields"], dict)


# CORE - DEFINITIONS FILE ---------------------------------------------------------------- #


def definitions_path(entry_name: str) -> str:
    """Give the path of the definitions file relative to the wired folder, under the folder named for the module's entry."""
    return f"{entry_name}/{DEFINITIONS_FILE_NAME}"


def read_definitions(wired_folder: Path, entry_name: str) -> Optional[List[dict]]:
    """Read the definitions of the module's entry in a wired folder, or None when the file is missing or does not hold a list of definitions."""
    try:
        data = json.loads((Path(wired_folder) / definitions_path(entry_name)).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    definitions = data.get("definitions") if isinstance(data, dict) else None
    if not isinstance(definitions, list) or not all(_is_definition(item) for item in definitions):
        return None
    return definitions
