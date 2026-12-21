"""The audit `code_form` over one module: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.code_form import AUDIT_NAME, code_form_findings
from lib.audits.findings import Finding
from lib.audits.inventory import CODE_SUFFIXES, list_text_files
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CORE - CODE FORM ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each way in which a Python or shell file of the module differs from the standard of form."""
    folder = context.target.folder
    return code_form_findings(list_text_files(folder, CODE_SUFFIXES), folder)
