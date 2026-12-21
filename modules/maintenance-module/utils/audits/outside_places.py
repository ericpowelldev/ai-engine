"""The audit `outside_places` over one module: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import CODE_SUFFIXES, list_text_files
from lib.audits.outside_places import AUDIT_NAME, outside_place_findings
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CORE - OUTSIDE PLACES ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each line of the module's code, tests and fixtures left out, that reaches the home folder or a shell startup file."""
    folder = context.target.folder
    return outside_place_findings(list_text_files(folder, CODE_SUFFIXES, with_tests=False), folder)
