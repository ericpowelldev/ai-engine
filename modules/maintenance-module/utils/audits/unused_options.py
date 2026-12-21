"""The audit `unused_options`: an option of the module's `module.json` that no code file of the module, its tests left out, names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from baseline.file_names import MODULE_FILE_NAME
from lib.audits.findings import Finding
from lib.audits.inventory import CODE_SUFFIXES, list_audited_files, read_lines
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext
audit_session = load_python_file(Path(__file__).resolve().parent / "audit_session.py", once=True)
declared_object = audit_session.declared_object

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "unused_options"
OPTIONS_FIELD = "options"

# HELPERS ---------------------------------------------------------------- #


def module_code(folder: Path) -> str:
    """Join the text of the module's code files, tests and fixtures left out."""
    return "\n".join("\n".join(read_lines(path)) for path in list_audited_files(folder, CODE_SUFFIXES, skip_tests=True))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each option of the module that no code file of the module names."""
    folder = context.target.folder
    options = declared_object(folder).get(OPTIONS_FIELD)
    if not isinstance(options, dict) or not options:
        return []
    code = module_code(folder)
    return [
        Finding(AUDIT_NAME, MODULE_FILE_NAME, 0, f"no code of the module names the option {key}")
        for key in options
        if not re.search(rf"\b{re.escape(key)}\b", code)
    ]
