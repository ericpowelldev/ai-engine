"""The audit `personal_data` over the engine outside `modules/`: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.personal_data import AUDIT_NAME, personal_data_findings
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files

# CORE - PERSONAL DATA ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each line of the engine's text files, fixtures included, that names a person, an address of mail, or an account."""
    return personal_data_findings(list_engine_files(context.root, with_fixtures=True, limits=context.limits), context.root)
