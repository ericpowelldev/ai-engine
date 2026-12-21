"""The audit `python_commands`: each document that tells the reader to run `python`, which a machine may lack, and names no other way to start Python."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Sequence

from lib.audits.findings import Finding
from lib.audits.inventory import read_lines, relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "python_commands"

# `python` as a command: a word of its own that an option, a script file, or a placeholder follows.
PYTHON_COMMAND_PATTERN = re.compile(r"(?<![\w/.-])python\s+(?:-\w|\S*\.py\b|<)")

# Either of these names another way to start Python: `python3`, or the launcher of Windows.
OTHER_WAY_PATTERN = re.compile(r"\bpython3\b|\bpy\s+-3")

# CORE - PYTHON COMMANDS ---------------------------------------------------------------- #


def python_command_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each line that runs `python` in a document that names no other way to start Python, with each path relative to the folder."""
    findings: List[Finding] = []
    for path in files:
        lines = read_lines(path)
        if any(OTHER_WAY_PATTERN.search(line) for line in lines):
            continue
        for number, line in enumerate(lines, start=1):
            if PYTHON_COMMAND_PATTERN.search(line):
                findings.append(Finding(AUDIT_NAME, relative_name(folder, path), number, "runs `python` and names no other command for a machine that lacks it"))
    return findings
