"""The audit `repeated_lines`: a long line that appears in more than one place of some files, or also in the other files given."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from lib.audits.findings import Finding
from lib.audits.inventory import read_lines, relative_name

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


def places_by_line(files: Sequence[Path], folder: Path, prefix: str = "") -> Dict[str, List[Tuple[str, int]]]:
    """Group the places of each countable line of the files, each path relative to the folder and shown after the prefix."""
    places: Dict[str, List[Tuple[str, int]]] = {}
    for path in files:
        for number, raw in enumerate(read_lines(path), start=1):
            line = raw.strip()
            if counts_as_repeatable(line):
                places.setdefault(line, []).append((prefix + relative_name(folder, path), number))
    return places


def describe_places(line: str, places: List[Tuple[str, int]]) -> str:
    """Say how often a line appears and where, showing the first places and the line in a short form."""
    shown = ", ".join(f"{path}:{number}" for path, number in places[:SHOWN_PLACES])
    more = f" and {len(places) - SHOWN_PLACES} more" if len(places) > SHOWN_PLACES else ""
    text = line if len(line) <= SHOWN_LINE_CHARS else line[:SHOWN_LINE_CHARS] + "..."
    return f"the line \"{text}\" appears {len(places)} times: {shown}{more}"


# CORE - REPEATED LINES ---------------------------------------------------------------- #


def repeated_line_findings(files: Sequence[Path], folder: Path, others: Sequence[Path] = (), others_folder: Path = Path(), others_prefix: str = "") -> List[Finding]:
    """Report each line of the files that appears in two or more places among the files and the others (more files, shown after the prefix and relative to their own folder), at its first place among the files."""
    own = places_by_line(files, folder)
    own_paths = {Path(path).resolve() for path in files}
    elsewhere = places_by_line([path for path in map(Path, others) if path.resolve() not in own_paths], others_folder, others_prefix)
    findings: List[Finding] = []
    for line, places in own.items():
        every_place = places + elsewhere.get(line, [])
        if len(every_place) > 1:
            findings.append(Finding(AUDIT_NAME, places[0][0], places[0][1], describe_places(line, every_place)))
    return findings
