"""The lead that opens the text of each tier's worker and of the explorer: what it is, how it works, and what it reports, with the size of a report from its limit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

# CONSTANTS ---------------------------------------------------------------- #

HOW_TO_WORK = (
    "- Make calls that don't depend on each other in one reply.\n"
    "- Search first, then read only the lines you need. Read a whole file when the brief says so."
)
BRIEF_COMES_FIRST = "What the brief says about the report comes first."

WORKER_ROLE = "You are a lean worker. Do the task of your brief and nothing else. When the work turns out to be another task than the brief says, stop and report that."
WORKER_REPORT = "- Report{size} what you did, what is still open, and each decision that the brief left to you."
WORKER_REPORT_SIZE = " in at most {limit} characters:"

EXPLORER_ROLE = "You are a read-only explorer. Search and read to answer the question of your brief, and change nothing."
EXPLORER_REPORT = "- Report the answer{size} with exact paths and lines and never a whole file."
EXPLORER_REPORT_SIZE = " in at most {limit} characters,"

# HELPERS ---------------------------------------------------------------- #


def lead_text(role: str, report: str, size: str, report_limit: int) -> str:
    """Write a lead: the role, then the bullets on the work and the report. A limit of 0 states no size."""
    report_line = report.format(size=size.format(limit=report_limit) if report_limit else "")
    return f"{role}\n\n{HOW_TO_WORK}\n{report_line} {BRIEF_COMES_FIRST}"


# CORE - LEADS ---------------------------------------------------------------- #


def worker_lead(report_limit: int) -> str:
    """Give the lead of a tier's worker."""
    return lead_text(WORKER_ROLE, WORKER_REPORT, WORKER_REPORT_SIZE, report_limit)


def explorer_lead(report_limit: int) -> str:
    """Give the lead of the explorer."""
    return lead_text(EXPLORER_ROLE, EXPLORER_REPORT, EXPLORER_REPORT_SIZE, report_limit)
