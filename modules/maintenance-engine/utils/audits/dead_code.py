"""The audit `dead_code` over the engine outside `modules/`: its judgment is the library's, and the code of the modules counts as a use."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.dead_code import AUDIT_NAME, dead_code_findings
from lib.audits.findings import Finding
from lib.audits.inventory import CODE_SUFFIXES, list_text_files
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files

# CORE - DEAD CODE ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each function of the engine outside `modules/` that no other line of the engine's code names."""
    files = list_engine_files(context.root, CODE_SUFFIXES, limits=context.limits)
    return dead_code_findings(files, list_text_files(context.root, CODE_SUFFIXES), context.root)
