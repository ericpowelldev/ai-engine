"""The form of one finding of a scripted audit, and the line that prints it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Finding:
    """One candidate problem: the audit that found it, the file inside the audited folder (empty for the folder as a whole), the line (0 for none), and what it is."""

    audit: str
    path: str
    line: int
    message: str


# CORE - FINDING RENDERING ---------------------------------------------------------------- #


def render_finding(finding: Finding) -> str:
    """Render a finding as one line: the audit, the place, and the message."""
    place = finding.path
    if finding.path and finding.line:
        place = f"{finding.path}:{finding.line}"
    return f"{finding.audit}: {place}: {finding.message}" if place else f"{finding.audit}: {finding.message}"
