"""The audit `python_commands` over one module: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import DOCUMENT_SUFFIXES, list_text_files
from lib.audits.python_commands import AUDIT_NAME, python_command_findings
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CORE - PYTHON COMMANDS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each line that runs `python` in a document of the module that names no other way to start Python."""
    folder = context.target.folder
    return python_command_findings(list_text_files(folder, DOCUMENT_SUFFIXES), folder)
