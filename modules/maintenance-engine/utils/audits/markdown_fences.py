"""The audit `markdown_fences` over the engine outside `modules/`: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import DOCUMENT_SUFFIXES
from lib.audits.markdown_fences import AUDIT_NAME, markdown_fence_findings
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files

# CORE - MARKDOWN FENCES ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each fence of the engine's Markdown documents that opens indented."""
    return markdown_fence_findings(list_engine_files(context.root, DOCUMENT_SUFFIXES, limits=context.limits), context.root)
