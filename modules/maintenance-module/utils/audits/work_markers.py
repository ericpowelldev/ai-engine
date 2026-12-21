"""The audit `work_markers`: a marker of unfinished work, as a whole upper case word, in a file of the module."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import list_audited_files, read_lines
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "work_markers"

# Each marker is written in two pieces so that this file does not hold the words it looks for.
MARKERS = ("TO" "DO", "FIX" "ME", "X" "XX", "HA" "CK", "T" "BD", "W" "IP")

MARKER_PATTERN = re.compile(r"\b(" + "|".join(MARKERS) + r")\b")

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each line of the module's files that holds a marker."""
    folder = context.target.folder
    findings: List[Finding] = []
    for path in list_audited_files(folder):
        for number, line in enumerate(read_lines(path), start=1):
            found = MARKER_PATTERN.search(line)
            if found:
                findings.append(Finding(AUDIT_NAME, path.relative_to(folder).as_posix(), number, f"the marker {found.group(1)} marks unfinished work"))
    return findings
