"""The lines of settings in effect, each with the source of its value."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from typing import Any, List, Mapping

from lib.options.dotted_path import NOT_SET, value_at

# CORE - SETTING LINES ---------------------------------------------------------------- #


def setting_lines(values: Mapping[str, Any], sources: Mapping[str, str]) -> List[str]:
    """List each sourced value as `path = value  [source]`, in path order, a path with no value left out."""
    found = ((path, value_at(values, path)) for path in sorted(sources))
    return [f"{path} = {json.dumps(value, sort_keys=True, ensure_ascii=False)}  [{sources[path]}]" for path, value in found if value is not NOT_SET]
