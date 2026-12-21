"""The audit `personal_data` over one module: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import list_text_files
from lib.audits.personal_data import AUDIT_NAME, personal_data_findings
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CORE - PERSONAL DATA ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each line of the module's text files, fixtures included, that names a person, an address of mail, or an account."""
    folder = context.target.folder
    return personal_data_findings(list_text_files(folder, with_fixtures=True), folder)
