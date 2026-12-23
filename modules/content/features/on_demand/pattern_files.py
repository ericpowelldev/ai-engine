"""A pattern file, which a wiring writes and a script reads: the file patterns of each name."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Mapping, Sequence

from lib.files.files import render_json_object

# CONSTANTS ---------------------------------------------------------------- #

# The key of a pattern file under which the file patterns of each name stand.
PATTERNS_KEY = "patterns"

# CORE - PATTERN FILES ---------------------------------------------------------------- #


def render_patterns(patterns_by_name: Mapping[str, Sequence[str]]) -> str:
    """Render the text of a pattern file from the file patterns of each name, in their order."""
    return render_json_object({PATTERNS_KEY: {name: list(patterns) for name, patterns in patterns_by_name.items()}})


def read_patterns(path: Path) -> Dict[str, List[str]]:
    """Read the file patterns of each name from a pattern file, empty when the file cannot be read or is not in its form."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    found = data.get(PATTERNS_KEY) if isinstance(data, dict) else None
    if not isinstance(found, dict):
        return {}
    return {name: list(patterns) for name, patterns in found.items() if isinstance(patterns, list) and all(isinstance(pattern, str) for pattern in patterns)}
