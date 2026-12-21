"""The audit `markdown_fences` over one module: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import DOCUMENT_SUFFIXES, list_text_files
from lib.audits.markdown_fences import AUDIT_NAME, markdown_fence_findings
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CORE - MARKDOWN FENCES ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each fence of the module's Markdown documents that opens indented."""
    folder = context.target.folder
    return markdown_fence_findings(list_text_files(folder, DOCUMENT_SUFFIXES), folder)
