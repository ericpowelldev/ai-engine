"""The leftovers that the wrap can offer to clean up, sorted by whose they are: the session's own, those that only a command of the session accounts for, those of others that are unused, and those that are left alone.

`gather_traces` turns the session's threads into the proof of what the session made, and `find_leftovers` sorts by it what is in the temporary folder, what matches the patterns in the system's temporary folder, and the untracked files beside an untracked file that the session wrote.
A file is the session's own when one of its threads wrote it with a tool that writes, or when its name or a folder of it has the session's identifier. An own file is marked when something else changed it after the session, or when it was there before the session's first write to it. A file that a command names, other than to read it, and that changed while that command could still run is known only from the command. Any other file is someone else's, and it is unused only when nothing in it changed since the time that the caller gives.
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
from functools import cached_property
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Set, Tuple

from lib.names.system_paths import is_link, native_path
from lib.transcripts.model import Command, Thread, WrittenFile

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class SessionTraces:
    """The proof of what a session made: its identifier, when it began, the times of its last and its first write to each file, the files that it found when it first wrote to them, and its commands, earliest first, with those that run in the background apart."""

    session_id: str = ""
    started: float = 0.0
    written: Dict[str, float] = field(default_factory=dict)
    first_written: Dict[str, float] = field(default_factory=dict)
    found: FrozenSet[str] = frozenset()
    commands: Tuple[Command, ...] = ()
    background: Tuple[Command, ...] = ()

    def wrote(self, path) -> bool:
        """Tell whether a thread of the session wrote a file with a tool that writes."""
        return path_key(path) in self.written

    def is_in_name(self, text: str) -> bool:
        """Tell whether a text has the session's identifier as a whole word."""
        return bool(self.session_id) and re.search(rf"(?<![A-Za-z0-9]){re.escape(self.session_id)}(?![A-Za-z0-9])", text) is not None

    @cached_property
    def written_below(self) -> Dict[str, float]:
        """The time of the session's last write below each folder."""
        times: Dict[str, float] = {}
        for path, moment in self.written.items():
            for folder in map(str, Path(path).parents):
                times[folder] = max(times.get(folder, 0.0), moment)
        return times

    @cached_property
    def command_times(self) -> List[float]:
        """The time of each command that does not run in the background."""
        return [command.timestamp for command in self.commands]

    def commands_at(self, moment: float, with_background: bool = True) -> List[str]:
        """Give the texts of the commands that could still run at a time."""
        latest = moment + CLOCK_SLACK_SECONDS
        near = self.commands[bisect_left(self.command_times, moment - COMMAND_SECONDS) : bisect_right(self.command_times, latest)]
        return [command.text for command in (*near, *(self.background if with_background else ())) if command.timestamp <= latest]

    def commands_since(self, moment: float) -> List[str]:
        """Give the texts of the commands that started at a time or later."""
        return [command.text for command in (*self.commands, *self.background) if command.timestamp >= moment]


@dataclass
class Leftover:
    """One file or folder: its path with `/` between its parts, the time of the newest write in it, which place it was found in, why it is in its group, whether something wrote to it after the last write that the session accounts for, and whether it was there before the session first wrote to it."""

    path: str
    modified: float
    place: str
    reason: str
    is_folder: bool = False
    is_changed_later: bool = False
    is_older: bool = False


@dataclass
class Leftovers:
    """The leftovers in their four groups. An item of `from_command` needs a yes of its own, as does one of `own` that is changed later or older, and an item of `left_alone` is never offered."""

    own: List[Leftover] = field(default_factory=list)
    from_command: List[Leftover] = field(default_factory=list)
    unused: List[Leftover] = field(default_factory=list)
    left_alone: List[Leftover] = field(default_factory=list)


@dataclass
class Survey:
    """What is in a file or a folder: each file and each folder with the time of its last write, the links among the files, the newest write of all, and what kept the look from being whole."""

    files: List[Tuple[Path, float]] = field(default_factory=list)
    folders: List[Tuple[Path, float]] = field(default_factory=list)
    links: List[Path] = field(default_factory=list)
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
    """The judgement of one file: its owner, the reason, whether something wrote to it after the session did, and whether it was there before the session first wrote to it."""

    owner: str
    reason: str
    is_changed_later: bool = False
    is_older: bool = False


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
# What the name of a tool has that changes a file which is there already.
EDITING_TOOL_WORD = "edit"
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


def birth_time(path) -> Optional[float]:
    """Give the time a file was made, or None where the system does not tell it."""
    try:
        return getattr(os.lstat(path), "st_birthtime", None)
    except OSError:
        return None


def is_repo(names: Iterable[str]) -> bool:
    """Tell whether the names in a folder are those of a git repository's top."""
    found = set(names)
    return GIT_ENTRY_NAME in found or BARE_REPO_NAMES <= found


# CORE - TRACES ---------------------------------------------------------------- #


def files_found(threads: Sequence[Thread], first: Dict[str, WrittenFile]) -> FrozenSet[str]:
    """Give the files that were there before their first write by the session, as the transcript proves it: the write was an edit, or a read of the file came before it."""
    read: Dict[str, float] = {}
    for item in (item for thread in threads for item in thread.file_reads if item.timestamp):
        read[item.path] = min(read.get(item.path, item.timestamp), item.timestamp)
    found = {key for key, item in first.items() if EDITING_TOOL_WORD in item.tool.lower()}
    for path, moment in read.items():
        key = path_key(path) if os.path.isabs(native_path(path)) else ""
        if key in first and moment < first[key].timestamp:
            found.add(key)
    return frozenset(found)


def gather_traces(threads: Sequence[Thread] = (), session_id: str = "", started: float = 0.0) -> SessionTraces:
    """Gather what a session's threads wrote and ran. What came before the session's start belongs to the session that this one was forked from, and a path that is not absolute proves nothing."""
    written: Dict[str, float] = {}
    first: Dict[str, WrittenFile] = {}
    for item in (item for thread in threads for item in thread.written_files):
        if os.path.isabs(native_path(item.path)) and (not item.timestamp or item.timestamp >= started):
            key = path_key(item.path)
            written[key] = max(written.get(key, 0.0), item.timestamp)
            if key not in first or item.timestamp < first[key].timestamp:
                first[key] = item
    commands = [replace(item, text=name_form(item.text)) for thread in threads for item in thread.commands if item.timestamp and item.timestamp >= started]
    commands.sort(key=lambda command: command.timestamp)
    return SessionTraces(
        session_id,
        started,
        written,
        {key: item.timestamp for key, item in first.items()},
        files_found(threads, first),
        tuple(item for item in commands if not item.background),
        tuple(item for item in commands if item.background),
    )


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
            is_linked = is_link(current)
            if is_linked:
                seen.links.append(current)
            if is_linked or not os.path.isdir(current):
                seen.files.append((current, modified))
                continue
            seen.folders.append((current, modified))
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


def is_from_command(texts: Iterable[str], place: Place, name: str) -> bool:
    """Tell whether one of some commands names a file, or a folder that the file is in, for more than to read it."""
    commands = [text for text in texts if place.word in text]
    if not commands:
        return False
    form = name_form(name)
    folders = [parent.as_posix() for parent in Path(form).parents if parent.name]
    return any(is_worked_on(text, form) or any(is_worked_on(text, folder, is_whole_folder=True) for folder in folders) for text in commands)


def is_change_known(traces: SessionTraces, place: Place, path: Path, modified: float, with_background: bool = True) -> bool:
    """Tell whether a write or a command of the session accounts for the last change of a file or a folder below a place. The path has no link in it."""
    key = os.path.normcase(path)
    written = traces.written.get(key, traces.written_below.get(key))
    if written is not None and modified <= written + COMMAND_SECONDS:
        return True
    return is_from_command(traces.commands_at(modified, with_background), place, path.relative_to(place.root).as_posix())


def is_older(traces: SessionTraces, path: Path) -> bool:
    """Tell whether a file that the session wrote was there before the first write. A new time of making proves nothing against the transcript, since a write can put a new file in the old one's place."""
    key = os.path.normcase(path)
    born = birth_time(path)
    return key in traces.found or (born is not None and born < traces.first_written[key] - CLOCK_SLACK_SECONDS)


def is_changed_after_session(traces: SessionTraces, path: str, top: str) -> bool:
    """Tell whether something that the session does not account for changed or removed a file of a repo after the session wrote it."""
    folder = Path(os.path.realpath(top))
    file = Path(os.path.realpath(path))
    written = traces.written.get(os.path.normcase(file))
    if written is None:
        return False
    place = Place(folder if folder in file.parents else file.parent, REPO_PLACE)
    try:
        return not is_change_known(traces, place, file, write_time(file))
    except OSError:
        return not is_from_command(traces.commands_since(written), place, file.relative_to(place.root).as_posix())


def judge_file(traces: SessionTraces, place: Place, path: Path, modified: float) -> Verdict:
    """Tell whose a file is, by the strongest proof there is. Its path has no link in it, since the root of a place has none and no search follows one."""
    name = path.relative_to(place.root).as_posix()
    if os.path.normcase(path) in traces.written:
        return Verdict(OWN, "this session wrote it", not is_change_known(traces, place, path, modified), is_older(traces, path))
    if traces.is_in_name(name):
        return Verdict(OWN, "its name has this session's identifier")
    if is_from_command(traces.commands_at(modified), place, name):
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
    marks = (any(verdict.is_changed_later for verdict in verdicts), any(verdict.is_older for verdict in verdicts))
    item = Leftover(entry.as_posix(), seen.latest, place.label, reason, is_folder, *marks)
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
