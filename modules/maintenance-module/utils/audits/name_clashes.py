"""The audit `name_clashes`: a procedure or an entry of the module that another module of the session's profile defines under the same name and of the same kind."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List

from lib.audits.findings import Finding

from audit_context import AuditContext, no_session_findings
from module_definitions import audited_modules, list_definitions

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "name_clashes"

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each name the module defines that another module defines too, with the other modules by name."""
    missing = no_session_findings(AUDIT_NAME, context)
    if missing:
        return missing
    listed = list_definitions(context.session, audited_modules(context.session, context.target))
    own_names = sorted({(item.kind, item.name) for item in listed if item.module == context.target.name})
    findings: List[Finding] = []
    for kind, name in own_names:
        others = sorted({item.module for item in listed if item.module != context.target.name and (item.kind, item.name) == (kind, name)})
        if others:
            findings.append(Finding(AUDIT_NAME, "", 0, f"the {kind} entry {name} is also defined by {', '.join(others)}"))
    return findings
