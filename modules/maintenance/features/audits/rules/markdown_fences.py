"""The audit `markdown_fences`: each code fence of Markdown documents that opens after indentation."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from .findings import Finding, excerpt
from .files import read_lines, relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "markdown_fences"
FENCE_PATTERN = re.compile(r"^(\s*)(`{3,}|~{3,})")

# HELPERS ---------------------------------------------------------------- #


def closes(fence: Tuple[str, int], line: str) -> bool:
    """Tell whether a line closes the open fence: the same mark, at least as long, and nothing after it."""
    found = FENCE_PATTERN.match(line)
    if not found or found.group(2)[0] != fence[0] or len(found.group(2)) < fence[1]:
        return False
    return line.strip() == found.group(2)


def indented_fences(lines: List[str]) -> List[int]:
    """Give the numbers of the lines that open a fence after some indentation. The lines inside an open fence are never fences."""
    numbers: List[int] = []
    open_fence: Optional[Tuple[str, int]] = None
    for number, line in enumerate(lines, start=1):
        if open_fence is not None:
            if closes(open_fence, line):
                open_fence = None
            continue
        found = FENCE_PATTERN.match(line)
        if found:
            open_fence = (found.group(2)[0], len(found.group(2)))
            if found.group(1):
                numbers.append(number)
    return numbers


# CORE - MARKDOWN FENCES ---------------------------------------------------------------- #


def markdown_fence_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each fence of the Markdown files that opens indented, with each path relative to the folder."""
    return [
        Finding(AUDIT_NAME, relative_name(folder, path), number, f"a code fence opens after indentation, before the line \"{excerpt(''.join(lines[number : number + 1]).strip())}\"")
        for path in files
        for lines in [read_lines(path)]
        for number in indented_fences(lines)
    ]
