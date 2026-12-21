"""The folder of the module that brings a text, and the fields of that module's `module.json` that the placeholders read."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

from lib.files.files import NotAnObjectError, read_json_object

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FILE_NAME = "module.json"

# CORE - MODULE FILE ---------------------------------------------------------------- #


def module_folder_of(facts) -> Optional[Path]:
    """Give the folder of the loaded module that brings a text, or None when the wiring's context does not list it."""
    for module in facts.context.modules:
        if module.name == facts.module:
            return Path(module.folder)
    return None


def module_field(folder: Path, key: str) -> Tuple[dict, str]:
    """Read one object field of a module's `module.json`, giving it (empty when it is missing) or an empty object and the problem."""
    try:
        data = read_json_object(folder / MODULE_FILE_NAME)
    except NotAnObjectError:
        return {}, f"{MODULE_FILE_NAME} does not hold an object"
    except (OSError, ValueError) as error:
        return {}, f"cannot read {MODULE_FILE_NAME}: {error}"
    value = data.get(key, {})
    if not isinstance(value, dict):
        return {}, f"{key} of {MODULE_FILE_NAME} is not an object"
    return value, ""
