"""The leftovers that the wrap can offer to clean up, sorted by whose they are: the session's own, those that only a command of the session accounts for, those of others that are unused, and those that are left alone.

`gather_traces` turns the session's threads into the proof of what the session made, and `find_leftovers` sorts by it what is in the temporary folder, what matches the patterns in the system's temporary folder, and the untracked files beside an untracked file that the session wrote.
A file is the session's own when one of its threads wrote it with a tool that writes, or when its name or a folder of it has the session's identifier. A file that a command names, other than to read it, and that changed while that command could still run is known only from the command. Any other file is someone else's, and it is unused only when nothing in it changed since the time that the caller gives.
A folder is one item when all that is in it has the same owner, judged by the newest write inside it, and else each part of it is an item. Nothing is called unused that is a link, that holds a git repository, that cannot be read whole, or that holds more than `MOST_ENTRIES` entries. This file removes nothing.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import tempfile
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field, replace
from fnmatch import fnmatch
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from lib.names.system_paths import is_link, native_path
from lib.transcripts.model import Command, Thread

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class SessionTraces:
    """The proof of what a session made: its identifier, the time of its last write to each file, and its commands, earliest first, with those that run in the background apart."""

    session_id: str = ""
    written: Dict[str, float] = field(default_factory=dict)
    commands: Tuple[Command, ...] = ()
    background: Tuple[Command, ...] = ()

    def wrote(self, path) -> bool:
        """Tell whether a thread of the session wrote a file with a tool that writes."""
        return path_key(path) in self.written

    def is_in_name(self, text: str) -> bool:
        """Tell whether a text has the session's identifier as a whole word."""
        return bool(self.session_id) and re.search(rf"(?<![A-Za-z0-9]){re.escape(self.session_id)}(?![A-Za-z0-9])", text) is not None

    def commands_at(self, moment: float) -> List[str]:
        """Give the texts of the commands that could still run at a time."""
        times = [command.timestamp for command in self.commands]
        near = self.commands[bisect_left(times, moment - COMMAND_SECONDS) : bisect_right(times, moment + CLOCK_SLACK_SECONDS)]
        return [command.text for command in (*near, *self.background) if command.timestamp <= moment + CLOCK_SLACK_SECONDS]


@dataclass
class Leftover:
    """One file or folder: its path with `/` between its parts, the time of the newest write in it, which place it was found in, why it is in its group, and whether something wrote to it after the last write that the session accounts for."""

    path: str
    modified: float
    place: str
    reason: str
    is_folder: bool = False
    is_changed_later: bool = False


@dataclass
class Leftovers:
    """The leftovers in their four groups. An item of `from_command` needs a yes of its own, and an item of `left_alone` is never offered."""

    own: List[Leftover] = field(default_factory=list)
    from_command: List[Leftover] = field(default_factory=list)
    unused: List[Leftover] = field(default_factory=list)
    left_alone: List[Leftover] = field(default_factory=list)


@dataclass
class Survey:
    """What is in a file or a folder: each file with the time of its last write, the newest write of all with the folders' own, and what kept the look from being whole."""

    files: List[Tuple[Path, float]] = field(default_factory=list)
    latest: float = 0.0
    problem: str = ""


@dataclass(frozen=True)
class Place:
    """A folder that is searched: its path, the label of its items, and a word that a command must have to mean a file in it, or an empty text."""

    root: Path
    label: str
    word: str = ""


@dataclass(frozen=True)
class Verdict:
    """The judgement of one file: its owner, the reason, and whether something wrote to it after the session did."""

    owner: str
    reason: str
    is_changed_later: bool = False


# CONSTANTS ---------------------------------------------------------------- #

TEMPORARY_PLACE = "temporary folder"
PATTERN_PLACE = "system's temporary folder"
REPO_PLACE = "untracked in a repo"

OWN = "own"
COMMAND = "command"
OTHERS = "others"

# How long after its start a command that does not run in the background is taken to still run and write.
COMMAND_SECONDS = 10 * 60
# How much earlier than the start of its command a file's time can read, since a file system rounds times.
CLOCK_SLACK_SECONDS = 2
# The most entries that a look into one folder reads.
MOST_ENTRIES = 100_000

# What separates the commands of one text, a redirection that writes no file, and the programs that only read what they name.
COMMAND_SEPARATOR = re.compile(r"[;|&\n]")
FILELESS_REDIRECTION = re.compile(r"\d?>+\s*(?:&\s*\d|/dev/null)")
READING_COMMAND = re.compile(r"\s*(?:bat|cat|cmp|diff|du|file|find|grep|head|jq|less|ls|more|rg|stat|tail|test|wc)\s(?!.*(?:>|\s-(?:delete|exec)))")

GIT_ENTRY_NAME = ".git"
# The entries that a git repository without a working tree has at its top.
BARE_REPO_NAMES = frozenset({"HEAD", "objects", "refs"})

NOT_READABLE = "it cannot be read whole"
TOO_MANY = "it holds too many files to check"
HOLDS_REPO = "it holds a git repository"
IS_LINK = "it is a link, which is not followed"
IN_USE = "it changed within the in-use time, and nothing shows that this session made it"
UNUSED = "another session's, not changed within the in-use time"

# HELPERS ---------------------------------------------------------------- #


def path_key(path) -> str:
    """Give the one text by which the spellings of a path are compared, with the links in it followed."""
    return os.path.normcase(os.path.realpath(native_path(str(path))))


def name_form(text: str) -> str:
    """Give a command's text or a file's name in the form in which the two are compared: without the escapes of spaces, with `/` between the parts of a path, and in one case where the system ignores it."""
    return re.sub("/+", "/", os.path.normcase(text.replace("\\ ", " ")).replace("\\", "/"))


def is_named(text: str, name: str, is_whole_folder: bool = False) -> bool:
    """Tell whether a text has a name as a whole, and for a folder, whether it names the folder itself and not only something in it."""
    inside = r"(?!/[\w.~-])" if is_whole_folder else ""
    return name in text and re.search(rf"(?<![\w.~-]){re.escape(name)}(?![\w~-])(?!\.\w){inside}", text) is not None


def is_worked_on(text: str, name: str, is_whole_folder: bool = False) -> bool:
    """Tell whether a command's text names a file or a folder for more than a program that only reads it."""
    if not is_named(text, name, is_whole_folder):
        return False
    parts = COMMAND_SEPARATOR.split(FILELESS_REDIRECTION.sub("", text))
    return any(is_named(part, name, is_whole_folder) and not READING_COMMAND.match(part) for part in parts)


def write_time(path) -> float:
    """Give the time a file, a folder, or a link was last written, or came to its place where the system records that, raising OSError when it cannot be read."""
    status = os.lstat(path)
    return max(status.st_mtime, status.st_ctime)


def is_repo(names: Iterable[str]) -> bool:
    """Tell whether the names in a folder are those of a git repository's top."""
    found = set(names)
    return GIT_ENTRY_NAME in found or BARE_REPO_NAMES <= found


# CORE - TRACES ---------------------------------------------------------------- #


def gather_traces(threads: Sequence[Thread] = (), session_id: str = "", started: float = 0.0) -> SessionTraces:
    """Gather what a session's threads wrote and ran. What came before the session's start belongs to the session that this one was forked from, and a path that is not absolute proves nothing."""
    written: Dict[str, float] = {}
    for item in (item for thread in threads for item in thread.written_files):
        if os.path.isabs(native_path(item.path)) and (not item.timestamp or item.timestamp >= started):
            key = path_key(item.path)
            written[key] = max(written.get(key, 0.0), item.timestamp)
    commands = [replace(item, text=name_form(item.text)) for thread in threads for item in thread.commands if item.timestamp and item.timestamp >= started]
    commands.sort(key=lambda command: command.timestamp)
    return SessionTraces(session_id, written, tuple(item for item in commands if not item.background), tuple(item for item in commands if item.background))


# CORE - LOOKING INSIDE ---------------------------------------------------------------- #


def survey(path: Path, is_repo_top: bool = False) -> Survey:
    """Look at a file or at everything in a folder, following no link, and stop at the first problem. The top of a repo's own working tree is looked into without its git entry when the caller says that it is one."""
    seen = Survey()
    waiting = [Path(path)]
    entries = 0
    try:
        while waiting:
            current = waiting.pop()
            modified = write_time(current)
            seen.latest = max(seen.latest, modified)
            if is_link(current) or not os.path.isdir(current):
                seen.files.append((current, modified))
                continue
            names = os.listdir(current)
            if is_repo_top and current == Path(path):
                names = [name for name in names if name != GIT_ENTRY_NAME]
            entries += len(names)
            if is_repo(names) or entries > MOST_ENTRIES:
                seen.problem = HOLDS_REPO if is_repo(names) else TOO_MANY
                return seen
            waiting.extend(current / name for name in names)
    except OSError:
        seen.problem = NOT_READABLE
    return seen


# CORE - JUDGING ---------------------------------------------------------------- #


def is_from_command(traces: SessionTraces, place: Place, name: str, modified: float) -> bool:
    """Tell whether a command that could still run when a file was last written names the file, or a folder that the file is in."""
    commands = [text for text in traces.commands_at(modified) if place.word in text]
    if not commands:
        return False
    form = name_form(name)
    folders = [parent.as_posix() for parent in Path(form).parents if parent.name]
    return any(is_worked_on(text, form) or any(is_worked_on(text, folder, is_whole_folder=True) for folder in folders) for text in commands)


def judge_file(traces: SessionTraces, place: Place, path: Path, modified: float) -> Verdict:
    """Tell whose a file is, by the strongest proof there is. Its path has no link in it, since the root of a place has none and no search follows one."""
    name = path.relative_to(place.root).as_posix()
    written = traces.written.get(os.path.normcase(path))
    is_commanded = is_from_command(traces, place, name, modified)
    if written is not None:
        is_changed_later = modified > written + COMMAND_SECONDS and not is_commanded
        return Verdict(OWN, "this session wrote it", is_changed_later)
    if traces.is_in_name(name):
        return Verdict(OWN, "its name has this session's identifier")
    if is_commanded:
        return Verdict(COMMAND, "a command of this session names it, and it was last written while that command could run")
    return Verdict(OTHERS, UNUSED)


def sort_entry(found: Leftovers, traces: SessionTraces, place: Place, entry: Path, in_use_since: float) -> None:
    """Put a file or a folder in its group, or each part of a folder in the group of that part when they differ in their owner."""
    seen = survey(entry)
    is_folder = entry.is_dir() and not is_link(entry)
    problem = IS_LINK if is_link(entry) else seen.problem
    if problem:
        found.left_alone.append(Leftover(entry.as_posix(), seen.latest, place.label, problem, is_folder))
        return
    verdicts = {judge_file(traces, place, path, modified) for path, modified in seen.files or [(entry, seen.latest)]}
    owners = {verdict.owner for verdict in verdicts}
    if len(owners) > 1:
        sort_parts(found, traces, place, entry, in_use_since)
        return
    is_in_use = owners == {OTHERS} and seen.latest >= in_use_since
    reason = IN_USE if is_in_use else "; ".join(sorted({verdict.reason for verdict in verdicts}))
    item = Leftover(entry.as_posix(), seen.latest, place.label, reason, is_folder, any(verdict.is_changed_later for verdict in verdicts))
    group = found.left_alone if is_in_use else {OWN: found.own, COMMAND: found.from_command, OTHERS: found.unused}[owners.pop()]
    group.append(item)


def sort_parts(found: Leftovers, traces: SessionTraces, place: Place, folder: Path, in_use_since: float) -> None:
    """Sort each entry of a folder, or leave the folder alone when it cannot be read."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        found.left_alone.append(Leftover(folder.as_posix(), 0.0, place.label, NOT_READABLE, True))
        return
    for name in names:
        sort_entry(found, traces, place, folder / name, in_use_since)


# CORE - PLACES ---------------------------------------------------------------- #


def sort_pattern_matches(found: Leftovers, traces: SessionTraces, patterns: Sequence[str], system_folder: Path, kept: Path, in_use_since: float) -> None:
    """Sort each entry of the system's temporary folder whose name matches a pattern, but not one that the kept folder is in."""
    try:
        names = sorted(name for name in os.listdir(system_folder) if any(fnmatch(name, pattern) for pattern in patterns))
    except OSError:
        return
    for name in names:
        if system_folder / name not in (kept, *kept.parents):
            sort_entry(found, traces, Place(system_folder, PATTERN_PLACE), system_folder / name, in_use_since)


def sort_untracked(found: Leftovers, traces: SessionTraces, untracked: Iterable[str], in_use_since: float) -> None:
    """Sort the untracked files that sit in one folder with an untracked file that the session wrote. Those that it wrote are left out, since they are its work, and so is what an item found before covers."""
    items = (*found.own, *found.from_command, *found.unused, *found.left_alone)
    covered = {Path(item.path) for item in items if item.reason != HOLDS_REPO}
    paths = sorted({Path(os.path.realpath(os.path.dirname(path))) / os.path.basename(path) for path in untracked if os.path.basename(path)})
    own = {path for path in paths if traces.wrote(path)}
    folders: Set[Path] = {path.parent for path in own}
    for path in paths:
        if path.parent in folders and path not in own and covered.isdisjoint((path, *path.parents)):
            sort_entry(found, traces, Place(path.parent, REPO_PLACE), path, in_use_since)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def find_leftovers(
    traces: SessionTraces, temporary_folder, patterns: Sequence[str], untracked: Iterable[str], in_use_since: float, system_folder: Optional[Path] = None
) -> Leftovers:
    """Find the leftovers of the temporary folder, of the patterns in the system's temporary folder, and among the untracked files of the repos, and sort them into their groups."""
    found = Leftovers()
    temporary = Path(os.path.realpath(temporary_folder))
    if temporary.is_dir():
        sort_parts(found, traces, Place(temporary, TEMPORARY_PLACE, name_form(Path(temporary_folder).name)), temporary, in_use_since)
    if patterns:
        sort_pattern_matches(found, traces, patterns, Path(os.path.realpath(system_folder or tempfile.gettempdir())), temporary, in_use_since)
    sort_untracked(found, traces, untracked, in_use_since)
    return found
