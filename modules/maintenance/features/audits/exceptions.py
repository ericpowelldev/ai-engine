"""What the exceptions of a target do to a run of its audits: which findings they cover, and which of them are out of form, name no audit, or cover nothing."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Callable, Collection, List, Mapping, Sequence, Tuple

from baseline.file_names import MODULES_FOLDER_NAME
from lib.forms.audit_exceptions import AUDIT_EXCEPTIONS_FILE, AUDIT_FIELD, PATH_FIELD, REASON_FIELD, TEXT_FIELD, exception_covers, read_exceptions

from .rules.findings import Finding, excerpt

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class CoveredFinding:
    """A finding that an exception covers, and the reason that the exception gives."""

    finding: Finding
    reason: str

    @property
    def is_open(self) -> bool:
        """Tell whether the finding is a problem that is still to be settled, and not one that is right to leave."""
        return self.reason.startswith(OPEN_START)


# CONSTANTS ---------------------------------------------------------------- #

# The name that the findings about the exceptions themselves carry.
EXCEPTIONS = "exceptions"

# How the reason of an exception starts whose finding is still to be settled.
OPEN_START = "Open:"

# HELPERS ---------------------------------------------------------------- #


def exception_finding(message: str) -> Finding:
    """Give a finding about the exceptions file of the target."""
    return Finding(EXCEPTIONS, AUDIT_EXCEPTIONS_FILE.as_posix(), 0, message)


def covers(exception: Mapping[str, str], finding: Finding) -> bool:
    """Tell whether an exception covers a finding."""
    return exception_covers(exception, finding.audit, finding.path, finding.message)


def describe(exception: Mapping[str, str]) -> str:
    """Name an exception by its audit, its file, and the start of its text."""
    place = f" in {exception[PATH_FIELD]}" if exception[PATH_FIELD] else ""
    return f"the exception for {exception[AUDIT_FIELD]}{place}, \"{excerpt(exception[TEXT_FIELD])}\","


def is_judged_with_engine(folder: Path, engine_root: Path) -> bool:
    """Tell whether an audit of the engine reads a folder too: one that lies in the engine and in no module of its `modules/`."""
    return engine_root in folder.parents and engine_root / MODULES_FOLDER_NAME not in folder.parents


# CORE - EXCEPTIONS ---------------------------------------------------------------- #


def exceptions_of_engine(folder: Path, engine_root: Path) -> List[Mapping[str, str]]:
    """Give the engine's own exceptions about the files of a target that an audit of the engine reads too, each with its path from the target's folder, or none for any other target."""
    if not is_judged_with_engine(folder, engine_root):
        return []
    place = PurePosixPath(folder.relative_to(engine_root).as_posix())
    stated = [(exception, PurePosixPath(exception[PATH_FIELD])) for exception in read_exceptions(engine_root)[0]]
    return [{**exception, PATH_FIELD: path.relative_to(place).as_posix()} for exception, path in stated if place in path.parents]


def split_covered(findings: Sequence[Finding], exceptions: Sequence[Mapping[str, str]]) -> Tuple[List[Finding], List[CoveredFinding]]:
    """Split the findings into those that no exception covers and those that one covers."""
    left: List[Finding] = []
    covered: List[CoveredFinding] = []
    for finding in findings:
        exception = next((exception for exception in exceptions if covers(exception, finding)), None)
        if exception is None:
            left.append(finding)
        else:
            covered.append(CoveredFinding(finding, exception[REASON_FIELD]))
    return left, covered


def unused_exceptions(exceptions: Sequence[Mapping[str, str]], findings: Sequence[Finding], is_judged: Callable[[str, str], bool]) -> List[Finding]:
    """Report each exception that covers none of the findings, where `is_judged` tells of its audit and its file that the run judged them."""
    return [
        exception_finding(f"{describe(exception)} covers no finding")
        for exception in exceptions
        if is_judged(exception[AUDIT_FIELD], exception[PATH_FIELD]) and not any(covers(exception, finding) for finding in findings)
    ]


def unknown_audits(exceptions: Sequence[Mapping[str, str]], audits: Collection[str]) -> List[Finding]:
    """Report each exception that names no audit of the target."""
    return [exception_finding(f"{describe(exception)} names no audit that judges this target") for exception in exceptions if exception[AUDIT_FIELD] not in audits]
