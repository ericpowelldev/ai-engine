"""The audit `repeated_lines` over one module: a long line of the module's files that appears in more than one place of them, or also in a document of the engine or of another module, tests and fixtures left out."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import DOCUMENT_SUFFIXES, list_audited_files, list_text_files
from lib.audits.repeated_lines import AUDIT_NAME, repeated_line_findings
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_PREFIX = "engine:"

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each line of the module's files that appears in two or more places of them or of the engine's documents, at its first place in the module."""
    folder = context.target.folder
    documents = list_text_files(context.engine_root, DOCUMENT_SUFFIXES, with_tests=False)
    return repeated_line_findings(list_audited_files(folder, skip_tests=True), folder, documents, context.engine_root, ENGINE_PREFIX)
