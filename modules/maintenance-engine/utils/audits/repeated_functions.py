"""The audit `repeated_functions` over the engine outside `modules/`: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.repeated_functions import AUDIT_NAME, repeated_function_findings
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files

# CORE - REPEATED FUNCTIONS ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each function of the engine's Python files outside `modules/`, tests and fixtures left out, whose body equals that of a function in another of those files."""
    files = list_engine_files(context.root, (".py",), limits=context.limits, with_tests=False)
    return repeated_function_findings(files, context.root, list_engine_files(context.root, (".py",), with_tests=False), context.root)
