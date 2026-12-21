"""The headings of a markdown text outside its code fences, and the section under one heading."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Sequence

from lib.documents.fences import fenced_line_indexes

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Heading:
    """One heading: the index of its line, its level from 1 to 6, and its title."""

    index: int
    level: int
    title: str


# CONSTANTS ---------------------------------------------------------------- #

FRONTMATTER_FENCE = "---"
HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.*?)\s*$")

# HELPERS ---------------------------------------------------------------- #


def _without_frontmatter(lines: List[str]) -> List[str]:
    """Drop the frontmatter block that opens a document's lines. A frontmatter that is never closed is kept as text."""
    if lines and lines[0].strip() == FRONTMATTER_FENCE:
        for index, line in enumerate(lines[1:], start=1):
            if line.strip() == FRONTMATTER_FENCE:
                return lines[index + 1 :]
    return lines


# CORE - HEADINGS ---------------------------------------------------------------- #


def headings(lines: Sequence[str]) -> List[Heading]:
    """List the headings of some lines, leaving out each line inside a code fence."""
    fenced = fenced_line_indexes(lines)
    found: List[Heading] = []
    for index, line in enumerate(lines):
        match = None if index in fenced else HEADING_PATTERN.match(line)
        if match:
            found.append(Heading(index, len(match.group(1)), match.group(2)))
    return found


def section_text(text: str, heading: Optional[str] = None) -> Optional[str]:
    """Give the text under a heading up to the next heading of the same or a higher level, or the whole text without its frontmatter when no heading is asked. None when the heading is absent."""
    lines = _without_frontmatter(text.splitlines())
    if not heading:
        return "\n".join(lines).strip("\n")
    found = headings(lines)
    for position, current in enumerate(found):
        if current.title == heading.strip():
            end = next((later.index for later in found[position + 1 :] if later.level <= current.level), len(lines))
            return "\n".join(lines[current.index + 1 : end]).strip("\n")
    return None
