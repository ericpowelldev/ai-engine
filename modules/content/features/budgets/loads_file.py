"""The loads file of a wired folder: its path in the module's folder of the wired folder, and reading it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

# CONSTANTS ---------------------------------------------------------------- #

LOADS_FILE_NAME = "loads.json"

# CORE - LOADS FILE ---------------------------------------------------------------- #


def read_loads(path: Path) -> Optional[dict]:
    """Read the loads file of the module in a wired folder, or None when it is missing or does not hold the lists of loads and always-on totals."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("loads"), list) or not isinstance(data.get("always_on_totals"), list):
        return None
    return data
