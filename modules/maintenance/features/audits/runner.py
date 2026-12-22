"""The run of the scripted audits on a module or on the engine."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.entry.script_session import script_engine_root
from lib.audits import machine_paths, personal_data
from lib.audits.findings import Finding

from .audit_context import AuditContext
from .module_audits import MODULE_AUDITS, SESSION_AUDITS
from .runner_settings import SCRIPTED_AUDITS_OPTION, TIMEOUT_OPTION, audit_options, count_problems
from .session import own_settings, read_session
from .shared_audits import SHARED_AUDITS, Audit
from .target import AuditTarget, choose_target

# CONSTANTS ---------------------------------------------------------------- #

# The audits that every run on the engine makes, whatever the option says.
ENGINE_ALWAYS = (machine_paths.AUDIT_NAME, personal_data.AUDIT_NAME)

# HELPERS ---------------------------------------------------------------- #


def audits_of(target: AuditTarget) -> Dict[str, Audit]:
    """Give the audits that judge a target, by name, in the order they run."""
    return SHARED_AUDITS if target.is_engine else {**SHARED_AUDITS, **MODULE_AUDITS}


def audits_to_run(target: AuditTarget, named: Sequence[str], turned_off: object) -> Dict[str, Audit]:
    """Give the audits to run, in their order: the ones named, or else each that the option does not turn off."""
    audits = audits_of(target)
    if named:
        return {name: audit for name, audit in audits.items() if name in named}
    off = turned_off if isinstance(turned_off, dict) else {}
    always = ENGINE_ALWAYS if target.is_engine else ()
    return {name: audit for name, audit in audits.items() if name in always or off.get(name) is not False}


def run_audit(name: str, audit: Audit, context: AuditContext) -> List[Finding]:
    """Run one audit, keeping, when there are limits, the findings about the files inside them and those that name no file. One that needs a session that could not be read, or that breaks, is a finding, so the others still run."""
    if name in SESSION_AUDITS and context.session is None:
        return [Finding(name, "", 0, f"the audit needs the session's profile, which cannot be read: {context.session_problem}")]
    try:
        findings = audit(context)
    except Exception as error:  # an audit that breaks is a finding, never the end of the run
        return [Finding(name, "", 0, f"the audit failed: {type(error).__name__}: {error}")]
    return [finding for finding in findings if not finding.path or context.is_within_limits(context.target.folder / finding.path)]


# CORE - SCRIPTED AUDITS ---------------------------------------------------------------- #


def find_findings(
    folder: object,
    named: Sequence[str],
    environ: Mapping[str, str],
    *,
    root: Optional[str] = None,
    limits: Sequence[str] = (),
) -> Tuple[Optional[List[Finding]], str]:
    """Run the audits named, or those that the option leaves on, on the module or the engine chosen, giving the findings (with limits, those about the files inside them and those that name no file), or None and why they cannot run."""
    target, problem = choose_target(folder, root, environ)
    if target is None:
        return None, problem
    unknown = [name for name in named if name not in audits_of(target)]
    if unknown:
        return None, f"unknown audit {', '.join(unknown)}; the audits are {', '.join(audits_of(target))}"
    missing = [limit for limit in limits if not Path(limit).exists()]
    if missing:
        return None, f"no such file or folder: {', '.join(missing)}"
    settings = own_settings(environ)
    problems = count_problems(settings, [TIMEOUT_OPTION])
    if problems:
        return None, problems[0]
    options = audit_options(settings)
    session, session_problem = read_session(environ)
    engine_root = target.folder if target.is_engine else Path(root or (session.places.engine_root if session is not None else script_engine_root(environ))).resolve()
    context = AuditContext(target, engine_root, session, options[TIMEOUT_OPTION], session_problem, tuple(Path(limit).resolve() for limit in limits))
    audits = audits_to_run(target, named, options.get(SCRIPTED_AUDITS_OPTION))
    return [finding for name, audit in audits.items() for finding in run_audit(name, audit, context)], ""
