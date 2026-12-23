"""The run of the scripted audits on a module or on the engine."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.entry.script_session import script_engine_root
from lib.forms.audit_exceptions import read_exceptions

from .audit_context import AuditContext
from .engine_audits import ENGINE_AUDITS
from .exceptions import CoveredFinding, exception_finding, exceptions_of_engine, split_covered, unknown_audits, unused_exceptions
from .module_audits import MODULE_AUDITS, SESSION_AUDITS
from .rules import machine_paths, personal_data
from .rules.findings import Finding
from .runner_settings import SCRIPTED_AUDITS_OPTION, TIMEOUT_OPTION, audit_options, count_problems
from .session import own_settings, read_session
from .shared_audits import SHARED_AUDITS, Audit
from .target import AuditTarget, choose_target
from .tests import TESTS

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class AuditResult:
    """What one audit gives: its findings, and whether it judged everything that it judges."""

    findings: List[Finding]
    is_whole: bool


@dataclass(frozen=True)
class AuditRun:
    """What a run of audits gives: the findings that no exception covers, those that one covers, and a line for each audit that was left out and that no option turned off."""

    findings: List[Finding]
    covered: List[CoveredFinding] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

# The audits that every run on the engine makes, whatever the option says.
ENGINE_ALWAYS = (machine_paths.AUDIT_NAME, personal_data.AUDIT_NAME)

# The audits that a run on the engine makes only for the paths it is given, or by name, since the engine's tests take long.
ENGINE_ON_REQUEST = (TESTS,)

# HELPERS ---------------------------------------------------------------- #


def audits_of(target: AuditTarget) -> Dict[str, Audit]:
    """Give the audits that judge a target, by name, in the order they run."""
    return {**SHARED_AUDITS, **(ENGINE_AUDITS if target.is_engine else MODULE_AUDITS)}


def audits_turned_on(target: AuditTarget, turned_off: object) -> Dict[str, Audit]:
    """Give the audits of a target that the option does not turn off."""
    off = turned_off if isinstance(turned_off, dict) else {}
    always = ENGINE_ALWAYS if target.is_engine else ()
    return {name: audit for name, audit in audits_of(target).items() if name in always or off.get(name) is not False}


def choose_audits(target: AuditTarget, named: Sequence[str], turned_off: object, has_limits: bool = False) -> Tuple[Dict[str, Audit], List[str]]:
    """Give the audits to run, in their order: the ones named, or else each that the option does not turn off, with a line for each that waits for a name or a path."""
    if named:
        return {name: audit for name, audit in audits_of(target).items() if name in named}, []
    audits = audits_turned_on(target, turned_off)
    waiting = [name for name in audits if name in ENGINE_ON_REQUEST and target.is_engine and not has_limits]
    notes = [f"the audit {name} did not run: on the engine it runs with --path, or with --audit {name}" for name in waiting]
    return {name: audit for name, audit in audits.items() if name not in waiting}, notes


def run_audit(name: str, audit: Audit, context: AuditContext) -> AuditResult:
    """Run one audit, keeping, when there are limits, the findings about the files inside them and those that name no file. One that needs a session that could not be read, or that breaks, is a finding, so the others still run. A finding without a file, from an audit that judges files, tells what it could not judge."""
    if name in SESSION_AUDITS and context.session is None:
        return AuditResult([Finding(name, "", 0, f"the audit needs the session's profile, which cannot be read: {context.session_problem}")], False)
    try:
        findings = audit(context)
    except Exception as error:  # an audit that breaks is a finding, never the end of the run
        return AuditResult([Finding(name, "", 0, f"the audit failed: {type(error).__name__}: {error}")], False)
    kept = [finding for finding in findings if not finding.path or context.is_within_limits(context.target.folder / finding.path)]
    return AuditResult(kept, name in SESSION_AUDITS or all(finding.path for finding in findings))


# CORE - SCRIPTED AUDITS ---------------------------------------------------------------- #


def apply_exceptions(results: Mapping[str, AuditResult], context: AuditContext, is_full: bool, notes: Sequence[str] = ()) -> AuditRun:
    """Leave out the findings that the target's exceptions cover, or the engine's about the same files, and report each of the target's own that covers nothing though its audit judged its file. A full run also reports each of them that names no audit, and on the engine, which the audit `layout` does not judge, each run reports those out of form."""
    folder = context.target.folder
    exceptions, problems = read_exceptions(folder)

    def is_judged(audit: str, path: str) -> bool:
        """Tell whether the run judged a file with an audit."""
        return audit in results and results[audit].is_whole and (not path or context.is_within_limits(folder / path))

    findings = [finding for result in results.values() for finding in result.findings]
    left, covered = split_covered(findings, [*exceptions, *exceptions_of_engine(folder, context.engine_root)])
    left.extend(exception_finding(problem) for problem in (problems if context.target.is_engine else ()))
    left.extend(unknown_audits(exceptions, audits_of(context.target)) if is_full else ())
    left.extend(unused_exceptions(exceptions, findings, is_judged))
    return AuditRun(left, covered, list(notes))


def run_audits(
    folder: object,
    named: Sequence[str],
    environ: Mapping[str, str],
    *,
    root: Optional[str] = None,
    limits: Sequence[str] = (),
) -> Tuple[Optional[AuditRun], str]:
    """Run the audits named, or those that the option leaves on, on the module or the engine chosen, giving what they found (with limits, about the files inside them, and what names no file), or None and why they cannot run."""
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
    audits, notes = choose_audits(target, named, options.get(SCRIPTED_AUDITS_OPTION), bool(limits))
    results = {name: run_audit(name, audit, context) for name, audit in audits.items()}
    return apply_exceptions(results, context, not named and not limits, notes), ""
