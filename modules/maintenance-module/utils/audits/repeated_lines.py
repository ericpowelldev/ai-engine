"""The audit `repeated_lines`: a long line that appears in more than one place of the module's files, tests and fixtures left out."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from lib.audits.findings import Finding
from lib.audits.inventory import list_audited_files, read_lines
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "repeated_lines"
MIN_LINE_CHARS = 40
IGNORED_STARTS = ("#", "//", "import ", "from ", "|---", "<!--")
SHOWN_PLACES = 5
SHOWN_LINE_CHARS = 60

# HELPERS ---------------------------------------------------------------- #


def counts_as_repeatable(line: str) -> bool:
    """Tell whether a stripped line is long enough and is no comment, import, or table rule."""
    return len(line) >= MIN_LINE_CHARS and not line.startswith(IGNORED_STARTS)


def places_by_line(folder: Path) -> Dict[str, List[Tuple[str, int]]]:
    """Group the places of each countable line of the module's files, its tests left out."""
    places: Dict[str, List[Tuple[str, int]]] = {}
    for path in list_audited_files(folder, skip_tests=True):
        for number, raw in enumerate(read_lines(path), start=1):
            line = raw.strip()
            if counts_as_repeatable(line):
                places.setdefault(line, []).append((path.relative_to(folder).as_posix(), number))
    return places


def describe_places(line: str, places: List[Tuple[str, int]]) -> str:
    """Say how often a line appears and where, showing the first places and the line in a short form."""
    shown = ", ".join(f"{path}:{number}" for path, number in places[:SHOWN_PLACES])
    more = f" and {len(places) - SHOWN_PLACES} more" if len(places) > SHOWN_PLACES else ""
    text = line if len(line) <= SHOWN_LINE_CHARS else line[:SHOWN_LINE_CHARS] + "..."
    return f"the line \"{text}\" appears {len(places)} times: {shown}{more}"


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each line that appears in two or more places, at its first place."""
    return [
        Finding(AUDIT_NAME, places[0][0], places[0][1], describe_places(line, places))
        for line, places in places_by_line(context.target.folder).items()
        if len(places) > 1
    ]
