"""The audit `writing`: each line of text files that holds an em-dash."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Sequence

from .findings import Finding, excerpt
from .files import read_lines, relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "writing"
EM_DASH = chr(0x2014)

# CORE - WRITING ---------------------------------------------------------------- #


def writing_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each line of the files that holds an em-dash, with each path relative to the folder."""
    return [
        Finding(AUDIT_NAME, relative_name(folder, path), number, f"an em-dash in the line \"{excerpt(line.strip(), line.strip().index(EM_DASH))}\"")
        for path in files
        for number, line in enumerate(read_lines(path), start=1)
        if EM_DASH in line
    ]
