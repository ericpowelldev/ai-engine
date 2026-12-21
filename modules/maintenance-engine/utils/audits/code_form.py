"""The audit `code_form` over the engine outside `modules/`: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.code_form import AUDIT_NAME, code_form_findings
from lib.audits.findings import Finding
from lib.audits.inventory import CODE_SUFFIXES
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files

# CORE - CODE FORM ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each way in which a Python or shell file of the engine differs from the standard of form."""
    return code_form_findings(list_engine_files(context.root, CODE_SUFFIXES, limits=context.limits), context.root)
