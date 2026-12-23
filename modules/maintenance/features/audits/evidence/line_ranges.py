"""The split of one file into runs of whole lines that each stay under a limit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List, Sequence, Tuple

# CORE - LINE RANGES ---------------------------------------------------------------- #


def split_into_line_ranges(lines: Sequence[str], limit: int) -> List[Tuple[int, int]]:
    """Group the lines of a file into runs of at most `limit` characters, each as its first and last line, counted from 1. A line over the limit is a run of its own, and a file with no lines gives none."""
    ranges: List[Tuple[int, int]] = []
    first, chars = 1, 0
    for number, line in enumerate(lines, start=1):
        if chars and chars + len(line) > limit:
            ranges.append((first, number - 1))
            first, chars = number, 0
        chars += len(line)
    return [*ranges, (first, len(lines))] if lines else []
