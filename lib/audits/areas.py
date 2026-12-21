"""The split of a module's files into areas that one reader each can read in full."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Optional, Sequence, Tuple

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Segment:
    """A run of whole lines of one file, counted from 1. A file with no lines is one segment with `last_line` 0."""

    path: str
    first_line: int
    last_line: int
    chars: int


# CONSTANTS ---------------------------------------------------------------- #

AREA_ID_PREFIX = "area-"

# HELPERS ---------------------------------------------------------------- #


def _line_chunks(lines: List[str], limit: int) -> Iterator[Tuple[int, int, int]]:
    """Group lines into runs of at most `limit` characters, as (first line, last line, characters). A line over the limit is a run of its own."""
    first, chars = 1, 0
    for number, line in enumerate(lines, start=1):
        if chars and chars + len(line) > limit:
            yield first, number - 1, chars
            first, chars = number, 0
        chars += len(line)
    yield first, len(lines), chars


def _read_text(path: Path) -> Optional[str]:
    """Read a file as text with bad bytes replaced, or None when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


# CORE - AREAS ---------------------------------------------------------------- #


def area_id(number: int) -> str:
    """Give the id of the area at a position, counted from 1."""
    return f"{AREA_ID_PREFIX}{number}"


def split_into_areas(files: Sequence[Tuple[str, str]], limit: int) -> List[List[Segment]]:
    """Pack files, given as (relative path, text) in their order, into areas of at most `limit` characters. A file that fits whole is never split, and a larger one starts its own area and is split between lines."""
    areas: List[List[Segment]] = [[]]
    used = 0
    for path, text in files:
        lines = text.splitlines(keepends=True)
        if len(text) <= limit:
            if used + len(text) > limit:
                areas.append([])
                used = 0
            areas[-1].append(Segment(path, 1, len(lines), len(text)))
            used += len(text)
            continue
        if areas[-1]:
            areas.append([])
        chunks = list(_line_chunks(lines, limit))
        for first, last, chars in chunks[:-1]:
            areas[-1].append(Segment(path, first, last, chars))
            areas.append([])
        first, last, chars = chunks[-1]
        areas[-1].append(Segment(path, first, last, chars))
        used = chars
    return [area for area in areas if area]


def segment_text(folder: Path, segment: Segment) -> Optional[str]:
    """Read the lines of a segment from the audited folder, or None when the file cannot be read."""
    text = _read_text(Path(folder) / segment.path)
    if text is None:
        return None
    return "".join(text.splitlines(keepends=True)[segment.first_line - 1 : segment.last_line])
