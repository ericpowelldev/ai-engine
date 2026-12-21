"""The loads file of a wired folder: its path under the folder named for the module's entry, and reading it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

# CONSTANTS ---------------------------------------------------------------- #

LOADS_FILE_NAME = "loads.json"

# CORE - LOADS FILE ---------------------------------------------------------------- #


def loads_path(entry_name: str) -> str:
    """Give the path of the loads file relative to the wired folder, under the folder named for the module's entry."""
    return f"{entry_name}/{LOADS_FILE_NAME}"


def read_loads(wired_folder: Path, entry_name: str) -> Optional[dict]:
    """Read the loads file of the module's entry in a wired folder, or None when it is missing or does not hold the lists of loads and always-on totals."""
    try:
        data = json.loads((Path(wired_folder) / loads_path(entry_name)).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("loads"), list) or not isinstance(data.get("always_on_totals"), list):
        return None
    return data
