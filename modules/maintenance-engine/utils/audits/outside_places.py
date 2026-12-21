"""The audit `outside_places` over the engine outside `modules/`: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import CODE_SUFFIXES
from lib.audits.outside_places import AUDIT_NAME, outside_place_findings
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files

# CORE - OUTSIDE PLACES ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each line of the engine's code outside `modules/`, tests and fixtures left out, that reaches the home folder or a shell startup file."""
    return outside_place_findings(list_engine_files(context.root, CODE_SUFFIXES, limits=context.limits, with_tests=False), context.root)
