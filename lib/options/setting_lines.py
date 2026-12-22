"""The lines of settings in effect, each with the source of its value."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from typing import Any, List, Mapping

# CONSTANTS ---------------------------------------------------------------- #

# The mark of a dotted path that leads to no value, which no value of a setting can equal.
_MISSING = object()

# HELPERS ---------------------------------------------------------------- #


def _value_at(values: Mapping[str, Any], path: str) -> Any:
    """Read the value at a dotted path, or the missing mark when the path leads nowhere."""
    found: Any = values
    for part in path.split("."):
        if not isinstance(found, Mapping) or part not in found:
            return _MISSING
        found = found[part]
    return found


# CORE - SETTING LINES ---------------------------------------------------------------- #


def setting_lines(values: Mapping[str, Any], sources: Mapping[str, str]) -> List[str]:
    """List each sourced value as `path = value  [source]`, in path order, a path with no value left out."""
    found = ((path, _value_at(values, path)) for path in sorted(sources))
    return [f"{path} = {json.dumps(value, sort_keys=True, ensure_ascii=False)}  [{sources[path]}]" for path, value in found if value is not _MISSING]
