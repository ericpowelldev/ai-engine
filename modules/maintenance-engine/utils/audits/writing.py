"""The audit `writing`: each line of the engine's text files, fixtures included, that holds an em-dash."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import read_lines

from engine_context import EngineContext
from engine_files import list_engine_files, relative_name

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
