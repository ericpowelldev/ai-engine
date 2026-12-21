"""The audit `machine_paths` over the engine outside `modules/`: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.machine_paths import AUDIT_NAME, host_values, machine_path_findings
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files

# CORE - MACHINE PATHS ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each line of the engine's text files, fixtures included, that holds the path of a home or user folder, or a value of the machine."""
    return machine_path_findings(list_engine_files(context.root, with_fixtures=True, limits=context.limits), context.root, context.machine_values)
