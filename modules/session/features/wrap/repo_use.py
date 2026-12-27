"""When a branch or a worktree was used, by the times of its files and the logs of git, whether a command of the session accounts for each use, and whether the session made it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from lib.runs.text_streams import STREAM_ENCODING

from .leftovers import CLOCK_SLACK_SECONDS, SessionTraces, is_named, name_form, write_time
from .repo_commands import MadeNames, made_names

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Use:
    """One use of a branch or a worktree: its time, and the words of which a command that made it names one, in the form of `name_form`."""

    moment: float
    words: Tuple[str, ...]


# CONSTANTS ---------------------------------------------------------------- #

LOG_TIME = re.compile(r"^(\S+) \S+ .*?> (\d+) [+-]\d{4}(?:\t(.*))?$")
LOG_SWITCH = re.compile(r"checkout: moving from (\S+) to (\S+)")
# The messages of a log that say what was committed, and that name the branch that was merged.
LOG_COMMIT = re.compile(r"(?:commit|cherry-pick|revert)\b[^:]*: (.+)")
LOG_MERGE = re.compile(r"merge (\S+): ")
# The git commands that change a branch or a worktree, after the options of git itself.
CHANGING_COMMAND = re.compile(
    r"\bgit(?:\.exe)?(?:\s+(?:-[cC]\s+(?:\"[^\"]*\"|'[^']*'|\S+)|--?\S+))*"
    r"\s+(?:am|branch|checkout|cherry-pick|commit|merge|pull|rebase|reset|restore|revert|switch|update-ref|worktree)(?![\w-])"
)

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


# CORE - USES ---------------------------------------------------------------- #


def use_of(moment: float, *words: str) -> Use:
    """Give a use that a command accounts for when it names one of some words."""
    return Use(moment, tuple(name_form(word) for word in words if word))


def switches(entries: Iterable[Tuple[str, float, str]]) -> Dict[str, List[Use]]:
    """Give, for each branch, the switches to or from it that a log of HEAD shows."""
    found: Dict[str, List[Use]] = {}
    for _before, moment, message in entries:
        switch = LOG_SWITCH.match(message)
        for name in set(switch.groups()) if switch else ():
            found.setdefault(name, []).append(use_of(moment, *switch.groups()))
    return found


def log_uses(entries: Iterable[Tuple[str, float, str]], names: Sequence[str], folders: Sequence[str]) -> List[Use]:
    """Give the uses that a log shows of a branch or a worktree with some names. A command that names one of the folders where it is checked out accounts for each of them, and else one that names what the log tells: the subject of a commit, or the branches of a switch or a merge."""
    uses = []
    for _before, moment, message in entries:
        told = LOG_COMMIT.match(message) or LOG_SWITCH.match(message)
        merge = LOG_MERGE.match(message)
        words = told.groups() if told else (*names, *(merge.groups() if merge else ()))
        uses.append(use_of(moment, *words, *folders))
    return uses


def file_uses(moment: Optional[float], logged: Iterable[Use], names: Sequence[str]) -> List[Use]:
    """Give the use that the time of a file of git shows, or none when a log shows the same one."""
    if moment is None or any(abs(use.moment - moment) <= CLOCK_SLACK_SECONDS for use in logged):
        return []
    return [use_of(moment, *names)]


def is_known_use(traces: SessionTraces, use: Use) -> bool:
    """Tell whether a git command of the session that could run at the time of a use accounts for it."""
    texts = traces.commands_at(use.moment, with_background=False)
    return any(CHANGING_COMMAND.search(text) and any(is_named(text, word) for word in use.words) for text in texts)


# CORE - MAKER ---------------------------------------------------------------- #


def names_made_at(traces: SessionTraces, made: Optional[float]) -> MadeNames:
    """Give the names of the branches and worktrees that the session's commands made around a time. A command in the background proves nothing, since it could run at any time."""
    return MadeNames() if made is None else made_names(traces.commands_at(made, with_background=False))
