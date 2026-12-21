"""The code fences of a text, whose lines are literal text for markers, placeholders, and headings."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List, Optional, Sequence, Set, Tuple

# CONSTANTS ---------------------------------------------------------------- #

FENCE_CHARACTERS = ("`", "~")
FENCE_LENGTH = 3

# HELPERS ---------------------------------------------------------------- #


def _fence_run(line: str) -> Optional[Tuple[str, int]]:
    """Give the character and the length of the fence that a line starts with, or None for a line that starts with none."""
    stripped = line.lstrip()
    for character in FENCE_CHARACTERS:
        length = len(stripped) - len(stripped.lstrip(character))
        if length >= FENCE_LENGTH:
            return character, length
    return None


# CORE - FENCES ---------------------------------------------------------------- #


def fenced_line_indexes(lines: Sequence[str]) -> Set[int]:
    """List the indexes of the lines inside a code fence, with the lines that open and close it. A fence closes on a run of its own character at least as long as the one that opened it, and a fence that is never closed runs to the end."""
    fenced: Set[int] = set()
    opening: Optional[Tuple[str, int]] = None
    for index, line in enumerate(lines):
        run = _fence_run(line)
        if opening is None:
            if run is not None:
                opening = run
                fenced.add(index)
            continue
        fenced.add(index)
        if run is not None and run[0] == opening[0] and run[1] >= opening[1]:
            opening = None
    return fenced


def fenced_spans(text: str) -> List[Tuple[int, int]]:
    """List the character spans of a text that lie inside a code fence, each from the start of its first line to the end of its last."""
    lines = text.splitlines(keepends=True)
    fenced = fenced_line_indexes(lines)
    spans: List[Tuple[int, int]] = []
    position = 0
    for index, line in enumerate(lines):
        end = position + len(line)
        if index in fenced:
            if spans and spans[-1][1] == position:
                spans[-1] = (spans[-1][0], end)
            else:
                spans.append((position, end))
        position = end
    return spans


def is_fenced(spans: Sequence[Tuple[int, int]], position: int) -> bool:
    """Tell whether a character position lies inside one of the fenced spans."""
    return any(start <= position < end for start, end in spans)
