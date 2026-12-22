"""The loads file of a wired folder: its path under the folder named for the module's key, and reading it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from lib.names.names import module_file_path

# CONSTANTS ---------------------------------------------------------------- #

LOADS_FILE_NAME = "loads.json"

# CORE - LOADS FILE ---------------------------------------------------------------- #


def loads_path(module_key: str) -> str:
    """Give the path of the loads file relative to the wired folder, under the folder named for the module's key."""
    return module_file_path(module_key, LOADS_FILE_NAME)


def read_loads(wired_folder: Path, module_key: str) -> Optional[dict]:
    """Read the loads file of the module in a wired folder, or None when it is missing or does not hold the lists of loads and always-on totals."""
    try:
        data = json.loads((Path(wired_folder) / loads_path(module_key)).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("loads"), list) or not isinstance(data.get("always_on_totals"), list):
        return None
    return data
