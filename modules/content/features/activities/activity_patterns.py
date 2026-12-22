"""File patterns of activities: the files under a folder, and those that patterns match."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from lib.patterns.file_patterns import pattern_expression

# CONSTANTS ---------------------------------------------------------------- #

# The most files a walk lists, so that a huge folder never stalls the start of a session.
MAX_FILES_WALKED = 20000

# CORE - MATCHING ---------------------------------------------------------------- #


def folder_files(folder: Path, limit: int = MAX_FILES_WALKED) -> List[str]:
    """List the files under a folder as paths relative to it with forward slashes, in name order, skipping each folder whose name starts with a dot and stopping at the limit."""
    found: List[str] = []
    for current, names, files in os.walk(folder):
        names[:] = sorted(name for name in names if not name.startswith("."))
        for file in sorted(files):
            found.append((Path(current) / file).relative_to(folder).as_posix())
            if len(found) >= limit:
                return found
    return found


def matching_files(files: Sequence[str], patterns_by_name: Dict[str, List[str]]) -> List[Tuple[str, List[str]]]:
    """Give each name with the files that match one of its patterns, in the order of the names, leaving out a name that matches none."""
    found = []
    for name, patterns in patterns_by_name.items():
        expressions = [pattern_expression(pattern) for pattern in patterns]
        matching = [path for path in files if any(expression.match(path) for expression in expressions)]
        if matching:
            found.append((name, matching))
    return found
