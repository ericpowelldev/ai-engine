"""The audit `validity`: a wiring issue that names the module, found by a dry run of the wiring of a temporary profile that builds on the session's profile and loads the module. The dry run writes nothing."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import platform
import tempfile
from pathlib import Path
from typing import List, Set, Tuple

from baseline.connectors.wire_profile import wire_profile
from baseline.file_names import LOAD_ORDER_FILE_NAME, PROFILE_FILE_NAME, stock_profile_folder_of
from baseline.launching.path_entry import machine_platform
from lib.audits.findings import Finding
from lib.files.files import render_json_object, write_whole
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext
no_session_findings = audit_context.no_session_findings
audit_session = load_python_file(Path(__file__).resolve().parent / "audit_session.py", once=True)
ModuleSession = audit_session.ModuleSession
loaded_module_at = audit_session.loaded_module_at

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "validity"
PROFILE_NAME = "module-audit"

# HELPERS ---------------------------------------------------------------- #


def brands_of(session: ModuleSession) -> List[str]:
    """Give the brands to wire: the profile's, else the session's own brand."""
    brands = list(session.resolved.profile.brands)
    return brands or ([session.brand] if session.brand else [])


def write_audit_profile(folder: Path, context: AuditContext, brands: List[str]) -> None:
    """Write a profile that builds on the session's profile, with a load order that adds the module when the session's profile does not load it."""
    session = context.session
    write_whole(folder / PROFILE_FILE_NAME, render_json_object({"name": PROFILE_NAME, "extends": session.places.profile_folder, "brands": brands}))
    if loaded_module_at(session, context.target.folder) is None:
        entry = {"path": str(context.target.folder)}
        write_whole(folder / LOAD_ORDER_FILE_NAME, render_json_object({"modules": [entry]}))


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
        return [Finding(AUDIT_NAME, "", 0, "the session's profile names no brand, so the module was not wired")]
    reported: Set[Tuple[str, str]] = set()
    with tempfile.TemporaryDirectory(prefix="module-audit-") as temporary:
        folder = Path(os.path.realpath(temporary)) / PROFILE_NAME
        write_audit_profile(folder, context, brands)
        for brand in brands:
            try:
                result = wire_profile(
                    str(folder),
                    brand,
                    engine_root=str(context.engine_root),
                    stock_profile_folder=stock_profile_folder_of(str(context.engine_root)),
                    home_folder=session.home_folder,
                    platform=machine_platform(platform.system()),
                    project_profile_folder=session.places.project_profile_folder,
                    dry_run=True,
                )
            except ValueError as error:
                return [Finding(AUDIT_NAME, "", 0, f"the module cannot be wired for {brand}: {error}")]
            reported |= issues_about(result.issues, context.target.name)
    return [Finding(AUDIT_NAME, "", 0, f"{source}: {message}") for source, message in sorted(reported)]
