"""When a branch or a worktree was last used, by the times of its files and the logs of git, and whether the session made it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from lib.runs.text_streams import STREAM_ENCODING

from .leftovers import SessionTraces, is_named, name_form, write_time

# CONSTANTS ---------------------------------------------------------------- #

LOG_TIME = re.compile(r"^(\S+) \S+ .*?> (\d+) [+-]\d{4}(?:\t(.*))?$")
LOG_SWITCH = re.compile(r"checkout: moving from (\S+) to (\S+)")
MAKING_COMMAND = re.compile(r"\bgit\b.*?\b(?:checkout|switch|branch|worktree)\b", re.DOTALL)

# CORE - TIMES ---------------------------------------------------------------- #


def time_of(path: Path) -> Optional[float]:
    """Give the time a file was last written, or None when it cannot be read."""
    try:
        return write_time(path)
    except OSError:
        return None


def newest(*times: Optional[float]) -> Optional[float]:
    """Give the newest of some times, or None when none is known."""
    return max((moment for moment in times if moment is not None), default=None)


def log_entries(path: Path) -> List[Tuple[str, float, str]]:
    """Give the entries of a reference's log, oldest first: the commit before, the time, and the message. A log that is missing has none."""
    try:
        lines = path.read_text(encoding=STREAM_ENCODING, errors="replace").split("\n")
    except OSError:
        return []
    return [(entry.group(1), float(entry.group(2)), entry.group(3) or "") for entry in map(LOG_TIME.match, lines) if entry]


def switch_times(entries: Iterable[Tuple[str, float, str]]) -> Dict[str, float]:
    """Give, for each branch that a log of HEAD shows a switch to or from, the time of the last one."""
    times: Dict[str, float] = {}
    for _before, moment, message in entries:
        switch = LOG_SWITCH.match(message)
        for name in switch.groups() if switch else ():
            times[name] = max(times.get(name, 0.0), moment)
    return times


# CORE - MAKER ---------------------------------------------------------------- #


def is_made_by_session(traces: SessionTraces, name: str, made: Optional[float]) -> bool:
    """Tell whether a git command of the session names a branch or a worktree that was made while that command could run."""
    return made is not None and any(MAKING_COMMAND.search(text) and is_named(text, name_form(name)) for text in traces.commands_at(made))
