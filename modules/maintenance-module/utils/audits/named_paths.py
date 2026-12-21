"""The audit `named_paths` over one module: a path in backticks that a document of the module names and that does not exist, relative to the document, the module, or the engine's root."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import DOCUMENT_SUFFIXES, list_text_files
from lib.audits.named_paths import AUDIT_NAME, named_path_findings
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each backticked path of the module's documents, fixtures left out, that exists relative to none of the document, the module, and the engine's root."""
    folder = context.target.folder
    return named_path_findings(list_text_files(folder, DOCUMENT_SUFFIXES), folder, [folder, context.engine_root])
