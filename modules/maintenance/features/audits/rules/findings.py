"""The form of one finding of a scripted audit, the excerpt that its message shows, and the line that prints it."""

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


# CONSTANTS ---------------------------------------------------------------- #

EXCERPT_CHARS = 80

# HELPERS ---------------------------------------------------------------- #


def excerpt(text: str, position: int = 0) -> str:
    """Give the stretch of a text around a position that a message shows, with each run of white space as one space and dots where the text goes on."""
    start = max(0, min(position - EXCERPT_CHARS // 2, len(text) - EXCERPT_CHARS))
    shown = " ".join(text[start : start + EXCERPT_CHARS].split())
    return f"{'...' if start else ''}{shown}{'...' if start + EXCERPT_CHARS < len(text) else ''}"


# CORE - FINDING RENDERING ---------------------------------------------------------------- #


def render_finding(finding: Finding) -> str:
    """Render a finding as one line: the audit, the place, and the message."""
    place = finding.path
    if finding.path and finding.line:
        place = f"{finding.path}:{finding.line}"
    return f"{finding.audit}: {place}: {finding.message}" if place else f"{finding.audit}: {finding.message}"
