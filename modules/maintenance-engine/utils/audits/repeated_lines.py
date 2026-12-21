"""The audit `repeated_lines` over the engine outside `modules/`: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.repeated_lines import AUDIT_NAME, repeated_line_findings
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files

# CORE - REPEATED LINES ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each long line of the engine's documents outside `modules/`, tests and fixtures left out, that appears in more than one place of them."""
    files = list_engine_files(context.root, (".md",), limits=context.limits, with_tests=False)
    return repeated_line_findings(files, context.root, list_engine_files(context.root, (".md",), with_tests=False), context.root)
