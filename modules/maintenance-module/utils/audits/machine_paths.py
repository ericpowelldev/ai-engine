"""The audit `machine_paths` over one module: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import list_text_files
from lib.audits.machine_paths import AUDIT_NAME, machine_path_findings
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CORE - MACHINE PATHS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each line of the module's text files, fixtures included, that holds the path of a home or user folder, or a value of the machine."""
    folder = context.target.folder
    return machine_path_findings(list_text_files(folder, with_fixtures=True), folder, context.machine_values)
