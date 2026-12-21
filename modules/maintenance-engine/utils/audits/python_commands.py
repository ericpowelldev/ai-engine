"""The audit `python_commands`: each document that tells the reader to run `python`, which a machine may lack, and names no other way to start Python."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import read_lines
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
DOCUMENT_SUFFIXES = engine_files.DOCUMENT_SUFFIXES
list_engine_files = engine_files.list_engine_files
relative_name = engine_files.relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "python_commands"

# `python` as a command: a word of its own that an option, a script file, or a placeholder follows.
PYTHON_COMMAND_PATTERN = re.compile(r"(?<![\w/.-])python\s+(?:-\w|\S*\.py\b|<)")

# Any of these names another way to start Python: `python3`, the launcher of Windows, or the engine's entry script, which finds a Python itself.
OTHER_WAY_PATTERN = re.compile(r"\bpython3\b|\bpy\s+-3|\brun\.sh\b")

# CORE - PYTHON COMMANDS ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each line that runs `python` in a document that names no other way to start Python."""
    findings: List[Finding] = []
    for path in list_engine_files(context.root, DOCUMENT_SUFFIXES, limits=context.limits):
        lines = read_lines(path)
        if any(OTHER_WAY_PATTERN.search(line) for line in lines):
            continue
        for number, line in enumerate(lines, start=1):
            if PYTHON_COMMAND_PATTERN.search(line):
                findings.append(Finding(AUDIT_NAME, relative_name(context.root, path), number, "runs `python` and names no other command for a machine that lacks it"))
    return findings
