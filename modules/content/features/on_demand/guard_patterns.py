"""The guard's check: which skills a file needs that a session has not loaded, and the line that says so."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Dict, List, Sequence

from lib.patterns.file_patterns import PATHS_IGNORE_CASE, pattern_expression

# CORE - THE GUARD'S CHECK ---------------------------------------------------------------- #


def missing_skills(skills: Dict[str, List[str]], loaded: Sequence[str], path: str, ignore_case: bool = PATHS_IGNORE_CASE) -> List[str]:
    """Give the skills, in the guard file's order, with a pattern that matches the path and that the loaded names do not list."""
    return [
        name
        for name, patterns in skills.items()
        if name not in loaded and any(pattern_expression(pattern, ignore_case).match(path) for pattern in patterns)
    ]


def blocked_message(path: str, missing: Sequence[str]) -> str:
    """Write the line that says why a write is blocked and what to load first."""
    names = ", ".join(missing)
    return f"Write blocked: {path} is governed by {names}, which this session has not loaded. Load {names}, then write the file again."
