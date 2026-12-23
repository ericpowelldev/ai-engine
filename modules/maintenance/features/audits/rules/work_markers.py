"""The scan for markers of unfinished work, each as a whole upper case word."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Sequence

from .files import read_lines, relative_name
from .findings import Finding

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "work_markers"

# Each marker is written in two pieces so that this file does not hold the words it looks for.
MARKER_PATTERN = re.compile(r"\b(" + "|".join(("TO" "DO", "FIX" "ME", "X" "XX", "HA" "CK", "T" "BD", "W" "IP")) + r")\b")

# CORE - WORK MARKERS ---------------------------------------------------------------- #


def work_marker_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each line of the files that holds a marker of unfinished work."""
    return [
        Finding(AUDIT_NAME, relative_name(folder, path), number, f"the marker {found.group(1)} marks unfinished work")
        for path in files
        for number, line in enumerate(read_lines(path), start=1)
        for found in [MARKER_PATTERN.search(line)]
        if found
    ]
