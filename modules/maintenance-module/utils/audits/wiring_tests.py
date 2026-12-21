"""The audit `wiring_tests` over one module: its judgment is the library's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.wiring_tests import AUDIT_NAME, wiring_test_findings
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CORE - WIRING TESTS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each folder of the module's wiring for one brand that has no test, and each script of a topic of its utils that no test names."""
    folder = context.target.folder
    return wiring_test_findings(folder, folder)
