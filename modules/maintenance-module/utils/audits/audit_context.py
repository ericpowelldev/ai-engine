"""What every scripted audit receives: the module audited, the engine's root, the session when one could be read, and the time limit of one test file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from lib.audits.findings import Finding
from lib.audits.machine_paths import MachineValue
from lib.files.python_file import load_python_file

audit_session = load_python_file(Path(__file__).resolve().parent / "audit_session.py", once=True)
AuditTarget = audit_session.AuditTarget
ModuleSession = audit_session.ModuleSession

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class AuditContext:
    """The inputs of an audit: the module, the engine's root, the session or None with the reason it could not be read, the time limit of one test file in seconds, and the machine's values to search for."""

    target: AuditTarget
    engine_root: Path
    session: Optional[ModuleSession]
    session_problem: str
    test_timeout_seconds: int
    machine_values: Tuple[MachineValue, ...] = ()


# CORE - SESSION FINDING ---------------------------------------------------------------- #


def no_session_findings(audit: str, context: AuditContext) -> List[Finding]:
    """Give the one finding of an audit that needs the session's profile when no session could be read, or none when there is a session."""
    if context.session is not None:
        return []
    return [Finding(audit, "", 0, f"the audit needs the session's profile, which cannot be read: {context.session_problem}")]
