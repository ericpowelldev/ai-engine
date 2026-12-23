"""The loads file of a wired folder: its path in the module's folder of the wired folder, and reading it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Sequence

from lib.options.number_checks import is_count

# CONSTANTS ---------------------------------------------------------------- #

LOADS_FILE_NAME = "loads.json"
# The fields that every always-on total and every load has.
TOTAL_FIELDS = ("path", "chars", "limit", "amended_limit", "hard_limit", "over")
LOAD_FIELDS = (*TOTAL_FIELDS, "content_type", "part", "kind", "added_chars", "by_itself", "exempt", "module_folder", "module_label")

# HELPERS ---------------------------------------------------------------- #


def _is_list_with(value: object, fields: Sequence[str]) -> bool:
    """Tell whether a value is a list of objects that each have every one of the fields."""
    return isinstance(value, list) and all(isinstance(item, dict) and item.keys() >= set(fields) for item in value)


# CORE - LOADS FILE ---------------------------------------------------------------- #


def read_loads(path: Path) -> Optional[dict]:
    """Read the loads file of the module in a wired folder, or None when it is missing or does not hold the lists of loads and always-on totals, each with all its fields, and a number of characters per token of 1 or more."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not _is_list_with(data.get("loads"), LOAD_FIELDS) or not _is_list_with(data.get("always_on_totals"), TOTAL_FIELDS):
        return None
    if not is_count(data.get("chars_per_token"), 1):
        return None
    return data
