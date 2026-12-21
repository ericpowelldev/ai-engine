"""The fields of a module's `module.json` that the placeholders read."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Tuple

from baseline.file_names import MODULE_FILE_NAME
from lib.files.files import read_json_object_or_problem

# CORE - MODULE FILE ---------------------------------------------------------------- #


def module_field(folder: Path, key: str) -> Tuple[dict, str]:
    """Read one object field of a module's `module.json`, giving it (empty when it is missing) or an empty object and the problem."""
    data, problem = read_json_object_or_problem(folder / MODULE_FILE_NAME)
    if data is None:
        return {}, problem
    value = data.get(key, {})
    if not isinstance(value, dict):
        return {}, f"{key} of {MODULE_FILE_NAME} is not an object"
    return value, ""
