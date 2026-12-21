"""The audit `named_paths` over the engine outside `modules/`: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.named_paths import AUDIT_NAME, named_path_findings
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files

# CORE - NAMED PATHS ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each backticked path of the engine's documents outside `modules/`, fixtures left out, that exists relative to neither its document nor the engine's root."""
    files = list_engine_files(context.root, (".md",), limits=context.limits)
    return named_path_findings(files, context.root, [context.root])
