"""The definitions file of a wired folder: its path under the folder named for the module's key, and reading it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from lib.names.names import module_file_path

# CONSTANTS ---------------------------------------------------------------- #

DEFINITIONS_FILE_NAME = "definitions.json"
DEFINITION_KEYS = ("content_type", "name", "module_folder", "module_label", "in_effect", "fields")

# HELPERS ---------------------------------------------------------------- #


def _is_definition(value: object) -> bool:
    """Tell whether a value is one definition: an object with every key, whether it is in effect a boolean, and its fields an object."""
    return isinstance(value, dict) and all(key in value for key in DEFINITION_KEYS) and isinstance(value["in_effect"], bool) and isinstance(value["fields"], dict)


# CORE - DEFINITIONS FILE ---------------------------------------------------------------- #


def definitions_path(module_key: str) -> str:
    """Give the path of the definitions file relative to the wired folder, under the folder named for the module's key."""
    return module_file_path(module_key, DEFINITIONS_FILE_NAME)


def read_definitions(wired_folder: Path, module_key: str) -> Optional[List[dict]]:
    """Read the definitions of the module in a wired folder, or None when the file is missing or does not hold a list of definitions."""
    try:
        data = json.loads((Path(wired_folder) / definitions_path(module_key)).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    definitions = data.get("definitions") if isinstance(data, dict) else None
    if not isinstance(definitions, list) or not all(_is_definition(item) for item in definitions):
        return None
    return definitions
