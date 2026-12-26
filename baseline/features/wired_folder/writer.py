"""Write wired files: kept in memory, then written whole at the end and only on a change, marked, logged, measured when they are a load, and never outside the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from baseline.file_names import WIRING_LOG_PATH
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.log import WiringLog, fingerprint, log_text, read_log
from baseline.features.wired_folder.mark import add_mark, has_mark
from baseline.features.wired_folder.target import resolve_target
from lib.files.files import differs_from_disk, once_closed, remove_empty_parents, write_whole
from lib.options.number_checks import is_count

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Change:
    """One change a run made, or in a dry run would make."""

    action: str
    path: str


@dataclass(frozen=True)
class Load:
    """One load of the agent in a write: its content-type, its part, the module that brought its text (empty for the writing module), the text or the size that is measured (neither for the whole written text), and the name of the item it measures (a skill's name, or the content-type of a piece of the always-on text), empty when it states none, the kind that its content-type chose for its body or always-on text, empty when it states none, and how many characters the amendments added to its text."""

    content_type: str
    part: str
    module: str = ""
    text: Optional[str] = None
    size: Optional[int] = None
    name: str = ""
    kind: str = ""
    added_chars: int = 0


# The loads that a write states: none, one, or several.
StatedLoads = Union[Load, Sequence[Load], None]


@dataclass(frozen=True)
class MeasuredLoad:
    """One measured load: the file it is written in, the module that brought it, its content-type, its part, its size in characters, the name of the item it measures and its kind, each empty when its write states none, and how many characters of its text the amendments added."""

    path: str
    module: str
    content_type: str
    part: str
    size: int
    name: str = ""
    kind: str = ""
    added_chars: int = 0


@dataclass(frozen=True)
class _Pending:
    """A write that the writer keeps for the end of the run."""

    text: str
    module: str
    connector: str
    loads: Tuple[Load, ...]


class ConnectorWriter:
    """The writer as one connector sees it: it writes under the connector's own module and name."""

    def __init__(self, writer: "Writer", module: str, connector: str) -> None:
        self._writer = writer
        self._module = module
        self._connector = connector

    @property
    def wired_folder(self) -> Path:
        """The wired folder this writer writes, as an absolute path."""
        return self._writer.wired_folder

    @property
    def dry_run(self) -> bool:
        """Whether the run only lists its changes and writes nothing."""
        return self._writer.dry_run

    @property
    def previous_log(self) -> Optional[WiringLog]:
        """A copy of the log that the wired folder held before this run, or None, so that no connector changes the writer's own."""
        return copy.deepcopy(self._writer.previous_log)

    def write(self, path: str, content: str, loads: StatedLoads = None, *, value: Any = None) -> bool:
        """Keep a file of the wired folder for the end of the run, with a value of plain JSON data that the log keeps for it, giving True when its content differs from the disk."""
        return self._writer.write(path, content, self._module, self._connector, loads, value=value)


# CONSTANTS ---------------------------------------------------------------- #

ACTION_CREATE = "create"
ACTION_REMOVE = "remove"
ACTION_UPDATE = "update"
PART_ALWAYS_ON = "always_on"
PART_BODY = "body"
PART_DESCRIPTION = "description"
LOAD_PARTS = (PART_ALWAYS_ON, PART_BODY, PART_DESCRIPTION)
SOURCE_NAME = "writer"

# HELPERS ---------------------------------------------------------------- #


def _is_link_or_file(target: Path) -> bool:
    """Tell whether a target is a file or a link, a link being its own thing."""
    return target.is_symlink() or target.is_file()


def _is_written_file(target: Path, written: List[Path]) -> bool:
    """Tell whether a target is the same file as one this run wrote, as on a disk that ignores the case of names."""
    if target.is_symlink():
        return False
    for other in written:
        try:
            if os.path.samefile(target, other):
                return True
        except OSError:
            continue
    return False


def _load_problem(load: object) -> Optional[str]:
    """Return what is wrong with one stated load, or None."""
    if not isinstance(load, Load):
        return f"{load!r} is not a load"
    if load.part not in LOAD_PARTS:
        return f"{load.part!r} is not a part of a load"
    if load.text is not None and load.size is not None:
        return "a load states its text or its size, not both"
    if load.size is not None and not is_count(load.size):
        return f"{load.size!r} is not the size of a load"
    if not is_count(load.added_chars):
        return f"{load.added_chars!r} is not a number of added characters"
    return None


def stated_loads(loads: StatedLoads) -> Tuple[Load, ...]:
    """Give the loads a write states as a tuple, raising ValueError for a wrong one, or for several where one measures the whole written text."""
    stated = () if loads is None else (loads,) if isinstance(loads, Load) else tuple(loads)
    for load in stated:
        problem = _load_problem(load)
        if problem:
            raise ValueError(problem)
    if len(stated) > 1 and any(load.text is None and load.size is None for load in stated):
        raise ValueError("each of several loads in one write states its text or its size")
    return stated


def measured_size(load: Load, written_text: str) -> int:
    """Give the size in characters of a load: its size, else its text's length, else the whole written text's length."""
    if load.size is not None:
        return load.size
    return len(load.text if load.text is not None else written_text)


# CORE - WRITER ---------------------------------------------------------------- #


class Writer:
    """The one way to write a wired file of one wired folder, with the wiring's log of the run."""

    def __init__(
        self,
        wired_folder: Path,
        dry_run: bool = False,
        brand: str = "",
        profile: str = "",
        project_profile: Optional[str] = None,
        project_profile_folder: Optional[str] = None,
        module_texts: Optional[Mapping[str, str]] = None,
    ) -> None:
        self.wired_folder = Path(wired_folder).resolve()
        self._module_texts: Dict[str, str] = dict(module_texts or {})
        self.dry_run = dry_run
        self.log = WiringLog(brand=brand, profile=profile, project_profile=project_profile, project_profile_folder=project_profile_folder)
        self.changes: List[Change] = []
        self._pending: Dict[str, _Pending] = {}
        self._collisions: List[str] = []
        self._users_files: Dict[str, None] = {}
        self._previous = read_log(self.wired_folder / WIRING_LOG_PATH)
        self._previous_paths = self._previous.file_paths() if self._previous else []

    @property
    def previous_log(self) -> Optional[WiringLog]:
        """The log that the wired folder held before this run, or None."""
        return self._previous

    def for_connector(self, module: str, connector: str) -> ConnectorWriter:
        """Give the writer as one connector sees it."""
        return ConnectorWriter(self, module, connector)

    def resolve(self, path: str) -> Path:
        """Return the absolute target of a path of the wired folder, raising for one that leads outside it."""
        return resolve_target(self.wired_folder, path)

    def carry_forward(self, module: str, connector: Optional[str] = None) -> None:
        """Keep the previous log's files of a module, or of one connector of it, as a run that could not wire them."""
        self.log.carry_forward(self._previous, module, connector)

    def write(self, path: str, content: str, module: str, connector: str, loads: StatedLoads = None, *, value: Any = None) -> bool:
        """Keep one marked file, the last write of a path winning, and give True when it differs from the disk. Its loads are measured with it, and the log keeps its value."""
        kept_loads = stated_loads(loads)
        target = self.resolve(path)
        relative = target.relative_to(self.wired_folder).as_posix()
        text = add_mark(target.name, content, self._module_text(module), connector)
        if self._is_users_file(target, relative):
            self._pending.pop(relative, None)
            self.log.drop_file(relative)
            self._users_files[relative] = None
            return False
        self._note_collision(relative, module, connector)
        self._pending[relative] = _Pending(text, module, connector, kept_loads)
        self.log.add_file(relative, module, connector, fingerprint(text.encode("utf-8")), copy.deepcopy(value))
        return differs_from_disk(target, text)

    def measured_loads(self) -> List[MeasuredLoad]:
        """List one entry per load of the kept writes, in path order and then in the order each write states them, each counted to the module that brought it."""
        return [
            MeasuredLoad(relative, load.module or pending.module, load.content_type, load.part, measured_size(load, pending.text), load.name, load.kind, load.added_chars)
            for relative, pending in sorted(self._pending.items())
            for load in pending.loads
        ]

    def _module_text(self, module: str) -> str:
        """Give a module as a mark or a message names it: its text when the wiring named it, else its key as it is."""
        return self._module_texts.get(module, module)

    def _note_collision(self, relative: str, module: str, connector: str) -> None:
        """Keep an issue for a path that is pending from a different module or connector, for `finish` to report."""
        pending = self._pending.get(relative)
        if pending is not None and (pending.module, pending.connector) != (module, connector):
            self._collisions.append(
                f"{relative!r} is written by module {self._module_text(pending.module)}, connector {pending.connector}, and again by module {self._module_text(module)}, connector {connector}; the later write is kept"
            )

    def _previous_targets(self) -> List[Path]:
        """List the targets of the previous log's files that lead inside the wired folder."""
        targets = []
        for relative in self._previous_paths:
            try:
                targets.append(self.resolve(relative))
            except (OSError, ValueError):
                continue
        return targets

    def _is_users_file(self, target: Path, relative: str) -> bool:
        """Tell whether the target is an existing file or link that the previous log does not list and that carries no mark."""
        if relative in self._previous_paths or not _is_link_or_file(target):
            return False
        if target.is_symlink():
            return True
        if _is_written_file(target, self._previous_targets()):
            return False
        try:
            return not has_mark(target.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            return True

    def finish(self, issues: Optional[Issues] = None) -> List[Change]:
        """Write the files that differ from the disk, remove the stale ones, write the log, and give every change."""
        collector = issues if issues is not None else Issues()
        for relative in self._users_files:
            collector.add(SOURCE_NAME, f"{relative!r} belongs to the architect and is left as it is")
        for message in self._collisions:
            collector.add(SOURCE_NAME, message)
        planned = self._plan_writes()
        if not self.dry_run:
            self._write_log(self.log.merged_with(self._previous), collector)
        for action, relative, target, text in planned:
            self._apply_write(action, relative, target, text, collector)
        self._remove_stale(collector)
        self.log.issues = collector.as_dicts()
        if not self.dry_run:
            self._write_log(self.log, collector)
        return list(self.changes)

    def _plan_writes(self) -> List[Tuple[str, str, Path, str]]:
        """List each kept file that differs from the disk, with its action."""
        planned = []
        for relative, pending in self._pending.items():
            target = self.resolve(relative)
            if differs_from_disk(target, pending.text):
                planned.append((ACTION_UPDATE if _is_link_or_file(target) else ACTION_CREATE, relative, target, pending.text))
        return planned

    def _apply_write(self, action: str, relative: str, target: Path, text: str, issues: Issues) -> None:
        """Write one planned file whole and record its change, or report the error that stopped it."""
        if not self.dry_run:
            try:
                write_whole(target, text)
            except (OSError, ValueError) as error:
                issues.add(SOURCE_NAME, f"{relative!r} was not written: {type(error).__name__}: {error}")
                return
        self.changes.append(Change(action, relative))

    def _remove_stale(self, issues: Issues) -> None:
        """Remove each file the previous log listed that this run neither wrote nor carried forward."""
        kept = set(self.log.file_paths())
        written = [self.resolve(relative) for relative in self._pending]
        for relative in self._previous_paths:
            if relative in kept:
                continue
            try:
                target = self.resolve(relative)
            except (OSError, ValueError) as error:
                issues.add(SOURCE_NAME, f"{relative!r} is left alone: {type(error).__name__}: {error}")
                continue
            if _is_link_or_file(target) and not _is_written_file(target, written):
                self._remove_file(relative, target, issues)

    def _remove_file(self, relative: str, target: Path, issues: Issues) -> None:
        """Remove one stale file, or a link itself, with its empty folders, and record the change."""
        if not self.dry_run:
            try:
                once_closed(target.unlink)
            except (OSError, ValueError) as error:
                issues.add(SOURCE_NAME, f"{relative!r} was not removed: {type(error).__name__}: {error}")
                return
            remove_empty_parents(target.parent, self.wired_folder)
        self.changes.append(Change(ACTION_REMOVE, relative))

    def _write_log(self, log: WiringLog, issues: Issues) -> None:
        """Write the log whole, or report the error that stopped it."""
        try:
            write_whole(self.wired_folder / WIRING_LOG_PATH, log_text(log))
        except (OSError, ValueError) as error:
            issues.add(SOURCE_NAME, f"the log was not written: {type(error).__name__}: {error}")
