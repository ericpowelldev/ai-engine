"""Reading a value of nested settings by its dotted path, such as `status.style`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Mapping

# CONSTANTS ---------------------------------------------------------------- #

# What stands for a path that leads to no value, which no value of a setting can equal.
NOT_SET = object()

# CORE - DOTTED PATHS ---------------------------------------------------------------- #


def value_at(values: Mapping[str, Any], path: str) -> Any:
    """Read the value at a dotted path, or give `NOT_SET` when the path leads nowhere."""
    found: Any = values
    for part in path.split("."):
        if not isinstance(found, Mapping) or part not in found:
            return NOT_SET
        found = found[part]
    return found
