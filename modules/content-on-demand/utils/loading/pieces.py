"""The pieces file of the guard: the file patterns of each piece loaded on demand, and which pieces a file needs that a session has not loaded."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

from lib.patterns.file_patterns import pattern_expression

# CONSTANTS ---------------------------------------------------------------- #

PIECES_KEY = "pieces"

# The folder that macOS names both `/tmp` and `/private/tmp`, among others.
PRIVATE_PREFIX = "/private"

# Whether file paths match without regard to case, as on the file systems of macOS.
PATHS_IGNORE_CASE = sys.platform == "darwin"

# HELPERS ---------------------------------------------------------------- #


def _without_private(path: str) -> str:
    """Give a path without a leading `/private`, so that both names of one folder compare alike."""
    return path[len(PRIVATE_PREFIX) :] if path.startswith(PRIVATE_PREFIX + "/") else path


# CORE - PIECES FILE ---------------------------------------------------------------- #


def render_pieces(pieces: Iterable[Tuple[str, Sequence[str]]]) -> str:
    """Render the pieces file from each piece's name and file patterns."""
    return json.dumps({PIECES_KEY: {name: list(patterns) for name, patterns in pieces}}, indent=2) + "\n"


def read_pieces(path: Path) -> Dict[str, List[str]]:
    """Read the file patterns of each piece from a pieces file, empty when it is missing or not in its form."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    pieces = data.get(PIECES_KEY) if isinstance(data, dict) else None
    if not isinstance(pieces, dict):
        return {}
    return {name: list(patterns) for name, patterns in pieces.items() if isinstance(patterns, list) and all(isinstance(item, str) for item in patterns)}


# CORE - THE GUARD'S CHECK ---------------------------------------------------------------- #


def relative_path(file_path: str, base: str, ignore_case: bool = PATHS_IGNORE_CASE) -> str:
    """Give a file's path relative to the base folder, else the path without its leading slashes."""
    path = _without_private(file_path)
    folder = _without_private(base.rstrip("/"))
    compared_path, compared_folder = (path.lower(), folder.lower()) if ignore_case else (path, folder)
    if folder and compared_path.startswith(compared_folder + "/"):
        return path[len(folder) + 1 :]
    return path.lstrip("/")


def missing_pieces(pieces: Dict[str, List[str]], loaded: Sequence[str], path: str, ignore_case: bool = PATHS_IGNORE_CASE) -> List[str]:
    """Give the pieces, in the pieces file's order, with a pattern that matches the path and that the loaded names do not list."""
    return [
        name
        for name, patterns in pieces.items()
        if name not in loaded and any(pattern_expression(pattern, ignore_case).match(path) for pattern in patterns)
    ]


def blocked_message(path: str, missing: Sequence[str]) -> str:
    """Write the line that says why a write is blocked and what to load first."""
    names = ", ".join(missing)
    return f"Write blocked: {path} is governed by {names}, which this session has not loaded. Load {names}, then write the file again."
