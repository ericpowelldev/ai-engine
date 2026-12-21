"""The audit `file_name_literals` over one module, judged against the names file of the engine at the engine root."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.file_name_literals import AUDIT_NAME, NAMES_FILE_LABEL, file_name_literal_findings
from lib.audits.findings import Finding
from lib.audits.inventory import list_text_files
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CORE - FILE NAME LITERALS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each string literal in the module's Python files, tests and fixtures left out, that equals a name of the engine's names file."""
    folder = context.target.folder
    return file_name_literal_findings(list_text_files(folder, (".py",), with_tests=False), folder, context.engine_root / NAMES_FILE_LABEL)
