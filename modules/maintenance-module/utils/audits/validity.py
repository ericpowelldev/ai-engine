"""The audit `validity`: a wiring issue that names the module, found by a dry run of the wiring of a temporary profile that builds on the session's profile and loads the module. The dry run writes nothing."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import platform
import tempfile
from pathlib import Path
from typing import List, Set, Tuple

from baseline.connectors.wire_profile import wire_profile
from baseline.file_names import stock_profile_folder_of
from baseline.launching.machine import machine_platform
from baseline.profiles.brands import agent_brands
from lib.audits.findings import Finding
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext
no_session_findings = audit_context.no_session_findings
audit_session = load_python_file(Path(__file__).resolve().parent / "audit_session.py", once=True)
wire_copy = load_python_file(Path(__file__).resolve().parents[1] / "wire_copy" / "wire_copy.py", once=True)
ModuleSession = audit_session.ModuleSession

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "validity"
PROFILE_NAME = "module-audit"

# HELPERS ---------------------------------------------------------------- #


def brands_of(session: ModuleSession) -> List[str]:
    """Give the brands to wire: those of the agent modules it loads, else the session's own brand."""
    brands = agent_brands(module.folder for module in session.resolved.modules)
    return brands or ([session.brand] if session.brand else [])


def issues_about(issues, name: str) -> Set[Tuple[str, str]]:
    """Keep the issues whose source or message names the module, as source and message pairs."""
    return {(issue.source, issue.message) for issue in issues if name in issue.source or name in issue.message}


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Wire the temporary profile once for each brand, writing nothing, and report the wiring issues about the module."""
    missing = no_session_findings(AUDIT_NAME, context)
    if missing:
        return missing
    session = context.session
    brands = brands_of(session)
    if not brands:
        return [Finding(AUDIT_NAME, "", 0, "the session has no brand, so the module was not wired")]
    reported: Set[Tuple[str, str]] = set()
    with tempfile.TemporaryDirectory(prefix="module-audit-") as temporary:
        folder = Path(os.path.realpath(temporary)) / PROFILE_NAME
        wire_copy.write_copy_profile(folder, session, context.target, PROFILE_NAME)
        for brand in brands:
            try:
                result = wire_profile(
                    str(folder),
                    brand,
                    engine_root=str(context.engine_root),
                    stock_profile_folder=stock_profile_folder_of(str(context.engine_root)),
                    home_folder=session.home_folder,
                    platform=machine_platform(platform.system()),
                    environ=os.environ,
                    project_profile_folder=session.places.project_profile_folder,
                    dry_run=True,
                )
            except ValueError as error:
                return [Finding(AUDIT_NAME, "", 0, f"the module cannot be wired for {brand}: {error}")]
            reported |= issues_about(result.issues, str(context.target.folder))
    return [Finding(AUDIT_NAME, "", 0, f"{source}: {message}") for source, message in sorted(reported)]
