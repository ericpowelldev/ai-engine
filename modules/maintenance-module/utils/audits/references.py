"""The audit `references`: a placeholder or a content link of the module's texts that names nothing that exists.

An include must name a document of the module and a heading it has, and a script a script of the module's own `module.json`. With the session's profile, a procedure link must name a procedure document or an entry of a loaded module or of the module itself, a `see` an entry of either, and an env one that the profile has and that is no secret.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path, PurePosixPath
from typing import List, Optional, Set

from lib.audits.findings import Finding
from lib.documents.headings import section_text

from audit_context import AuditContext
from audit_session import declared_object
from module_definitions import PROCEDURE_KIND, audited_modules, list_definitions

LINKS_FOLDER = str(Path(__file__).resolve().parents[1] / "links")
if LINKS_FOLDER not in sys.path:
    sys.path.insert(0, LINKS_FOLDER)

import content_links  # noqa: E402

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "references"
SCRIPTS_FIELD = "scripts"

# HELPERS ---------------------------------------------------------------- #


def include_problem(reference: content_links.Reference, folder: Path) -> str:
    """Say what is wrong with an include: a file outside the module or missing, or a heading the file lacks."""
    label = f"{reference.name}#{reference.heading}" if reference.heading else reference.name
    pure = PurePosixPath(reference.name)
    if pure.is_absolute() or ".." in pure.parts:
        return f"the include {label} leads outside the module"
    place = folder / reference.name
    if not place.is_file():
        return f"the include {label} is not a file of the module"
    try:
        section = section_text(place.read_text(encoding="utf-8"), reference.heading or None)
    except (OSError, UnicodeDecodeError) as error:
        return f"the include {label} cannot be read: {error}"
    return "" if section is not None else f"the include {label} has no such heading"


def script_problem(name: str, folder: Path) -> str:
    """Say what is wrong with a script placeholder: a name the module's `module.json` does not list as a script."""
    scripts = declared_object(folder).get(SCRIPTS_FIELD)
    return "" if isinstance(scripts, dict) and name in scripts else f"script {name} is not a script of the module's module.json"


def env_problem(name: str, context: AuditContext) -> str:
    """Say what is wrong with an env placeholder: a secret, which is never filled in, or an env the profile does not have."""
    envs = context.session.resolved.envs
    if name in envs.secrets:
        return f"env {name} is a secret and is never filled in"
    return "" if name in envs.values else f"env {name} is not an env of the profile"


def link_problem(reference: content_links.Reference, context: AuditContext, procedures: Set[str], entries: Set[str]) -> Optional[str]:
    """Say what is wrong with one placeholder or content link, give an empty text when it resolves, or None when it needs a session that could not be read."""
    folder = context.target.folder
    if reference.form == content_links.FORM_INCLUDE:
        return include_problem(reference, folder)
    if reference.form == content_links.FORM_SCRIPT:
        return script_problem(reference.name, folder)
    if context.session is None:
        return None
    if reference.form == content_links.FORM_ENV:
        return env_problem(reference.name, context)
    if reference.form == content_links.FORM_PROCEDURE:
        return "" if reference.name in procedures | entries else f"procedure {reference.name} is no procedure or entry of any module"
    return "" if reference.name in entries else f"the see {reference.name} names no entry of any module"


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each placeholder and content link of the module that names nothing that exists, and say once when the session was needed and could not be read."""
    procedures: Set[str] = set()
    entries: Set[str] = set()
    if context.session is not None:
        listed = list_definitions(context.session, audited_modules(context.session, context.target))
        procedures = {item.name for item in listed if item.kind == PROCEDURE_KIND}
        entries = {item.name for item in listed if item.kind != PROCEDURE_KIND}
    findings: List[Finding] = []
    unchecked = False
    for reference in content_links.scan_module(context.target.folder, context.target.name):
        problem = link_problem(reference, context, procedures, entries)
        if problem is None:
            unchecked = True
        elif problem:
            findings.append(Finding(AUDIT_NAME, reference.path, reference.line, problem))
    if unchecked:
        findings.append(Finding(AUDIT_NAME, "", 0, f"the procedures, the sees, and the envs were not checked, since the session's profile cannot be read: {context.session_problem}"))
    return findings
