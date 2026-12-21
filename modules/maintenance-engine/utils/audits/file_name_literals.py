"""The audit `file_name_literals` over the engine outside `modules/`: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.file_name_literals import AUDIT_NAME, NAMES_FILE_LABEL, file_name_literal_findings
from lib.audits.findings import Finding
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files

# CORE - FILE NAME LITERALS ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each string literal in the engine's Python files outside `modules/`, tests and fixtures left out, that equals a name of the engine's names file."""
    files = list_engine_files(context.root, (".py",), limits=context.limits, with_tests=False)
    return file_name_literal_findings(files, context.root, context.root / NAMES_FILE_LABEL)
