"""The audit `name_clashes`: a procedure or an entry of the module that another module of the session's profile defines under the same name and of the same kind."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from baseline.issues.issues import module_texts
from lib.audits.findings import Finding
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext
no_session_findings = audit_context.no_session_findings
module_definitions = load_python_file(Path(__file__).resolve().parent / "module_definitions.py", once=True)
audited_modules = module_definitions.audited_modules
list_definitions = module_definitions.list_definitions

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "name_clashes"

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each name the module defines that another module defines too, with the other modules by folder and label."""
    missing = no_session_findings(AUDIT_NAME, context)
    if missing:
        return missing
    listed = list_definitions(context.session, audited_modules(context.session, context.target))
    texts = module_texts(context.session.resolved.modules)
    own_names = sorted({(item.kind, item.name) for item in listed if item.module == context.target.key})
    findings: List[Finding] = []
    for kind, name in own_names:
        others = sorted({item.module for item in listed if item.module != context.target.key and (item.kind, item.name) == (kind, name)})
        if others:
            findings.append(Finding(AUDIT_NAME, "", 0, f"the {kind} entry {name} is also defined by {', '.join(texts[key] for key in others)}"))
    return findings
