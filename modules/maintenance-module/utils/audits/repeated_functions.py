"""The audit `repeated_functions` over one module: the functions of the module whose body equals that of a function of another file of the module or of the engine's baseline and library."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from baseline.file_names import BASELINE_FOLDER_NAME, LIB_FOLDER_NAME
from lib.audits.findings import Finding
from lib.audits.inventory import list_text_files
from lib.audits.repeated_functions import AUDIT_NAME, repeated_function_findings
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_PREFIX = "engine:"

# CORE - REPEATED FUNCTIONS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each function of the module's Python files, tests and fixtures left out, whose body equals that of a function in another file of the module or in the engine's `baseline/` or `lib/`."""
    folder = context.target.folder
    engine_files = [path for name in (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME) for path in list_text_files(context.engine_root / name, (".py",), with_tests=False)]
    return repeated_function_findings(list_text_files(folder, (".py",), with_tests=False), folder, engine_files, context.engine_root, ENGINE_PREFIX)
