"""The audit `outside_places`: each line of code that reaches the home folder or a shell startup file, as a candidate that a person judges."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Sequence

from lib.audits.findings import Finding
from lib.audits.inventory import read_lines, relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "outside_places"

# The names of the shell startup files, without their leading dot.
STARTUP_FILE_NAMES = ("zshrc", "bashrc", "bash_profile", "zprofile", "profile")
STARTUP_FILE_PATTERN = re.compile(r"(?<![\w.])\.(?:" + "|".join(STARTUP_FILE_NAMES) + r")(?![\w/\\-])")
HOME_CALL_PATTERN = re.compile(r"\bPath\.home\(|\bexpand" + "user\\b")

# CORE - OUTSIDE PLACES ---------------------------------------------------------------- #


def outside_place_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each line of the code files that asks for the home folder or names a shell startup file, with each path relative to the folder."""
    return [
        Finding(AUDIT_NAME, relative_name(folder, path), number, "the line reaches the home folder or a shell startup file")
        for path in files
        for number, line in enumerate(read_lines(path), start=1)
        if HOME_CALL_PATTERN.search(line) or STARTUP_FILE_PATTERN.search(line)
    ]
