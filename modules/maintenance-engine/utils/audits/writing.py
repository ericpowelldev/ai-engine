"""The audit `writing`: each line of the engine's text files, fixtures included, that holds an em-dash."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import read_lines
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files
relative_name = engine_files.relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "writing"
EM_DASH = chr(0x2014)

# CORE - WRITING ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each line of the engine's text files, fixtures included, that holds an em-dash."""
    findings: List[Finding] = []
    for path in list_engine_files(context.root, with_fixtures=True, limits=context.limits):
        for number, line in enumerate(read_lines(path), start=1):
            if EM_DASH in line:
                findings.append(Finding(AUDIT_NAME, relative_name(context.root, path), number, "an em-dash"))
    return findings
