"""The audit `dead_code` over one module: the functions of the module that no line of the engine's code or of the module names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.dead_code import AUDIT_NAME, dead_code_findings
from lib.audits.findings import Finding
from lib.audits.inventory import CODE_SUFFIXES, list_text_files
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CORE - DEAD CODE ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each function of the module that no line of the engine's code at the engine root, or of the module, names."""
    folder = context.target.folder
    return dead_code_findings(list_text_files(folder, CODE_SUFFIXES), list_text_files(context.engine_root, CODE_SUFFIXES), folder)
