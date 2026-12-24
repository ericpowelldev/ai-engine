"""The change to the machine: the launcher folder on the path, the variables of the desktop apps, and the functions of the agents' own commands, planned, made, noted in the engine's record, and taken back."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.launching.launchers import load_record, on_path, path_lines, write_record
from baseline.features.launching.machine import WINDOWS, Machine, bin_folder_of
from baseline.features.launching.plain_commands import PlainCommand, powershell_alias, shell_function
from baseline.features.launching.shell_lines import export_line
from baseline.features.launching.startup_file import (
    BrokenBlock,
    block_holds_path,
    block_span,
    lines_that_set,
    read_startup_text,
    shell_startup_file,
    with_block,
    without_block,
    write_startup_text,
)
from baseline.features.launching.windows_user_values import UserValues, plan_user_values, take_back_user_values
from lib.files.files import object_of
from lib.names.names import real_path, same_folder

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class PlannedChange:
    """A change that is not yet made: what to show of it, and what making it starts from."""

    # What To Show //

    place: str
    lines: List[str]
    needed: bool
    by_hand: bool = False
    others: List[str] = field(default_factory=list)
    problem: str = ""

    # What Making It Starts From //

    platform: str = ""
    bin_folder: str = ""
    desktops: Tuple[Tuple[str, str], ...] = ()
    commands: Tuple[PlainCommand, ...] = ()
    path_held: bool = False
    startup_file: str = ""


@dataclass(frozen=True)
class StartupChange:
    """The startup file's text now and after the change, and the lines of its new block."""

    before: str
    after: str
    block: List[str]


# CONSTANTS ---------------------------------------------------------------- #

# The record's key for the change to the machine, and the keys of its note on a startup file
MACHINE_KEY = "machine"
STARTUP_FILE_KEY = "startup_file"
CREATED_KEY = "created"
ADDED_BREAK_KEY = "added_break"

# The key of its notes on the profile scripts of PowerShell, each like that on a startup file, by the script's path
POWERSHELL_FILES_KEY = "powershell_files"

USER_VALUES_PLACE = "the account's environment variables"
UNKNOWN_SHELL_PLACE = "the startup file of your shell"

# HELPERS ---------------------------------------------------------------- #


def _noted(record: Mapping[str, Any]) -> Dict[str, Any]:
    """Give the record's note on the change to the machine, or an empty one."""
    note = record.get(MACHINE_KEY)
    return note if isinstance(note, dict) else {}


def _powershell_notes(noted: Mapping[str, Any]) -> Dict[str, Any]:
    """Give the notes on the profile scripts of PowerShell."""
    return dict(object_of(noted.get(POWERSHELL_FILES_KEY)))


def _with_powershell_notes(note: Mapping[str, Any], files: Mapping[str, Any]) -> Dict[str, Any]:
    """Give a note with these notes on the profile scripts of PowerShell, without empty ones."""
    kept = {file: file_note for file, file_note in files.items() if file_note}
    rest = {key: value for key, value in note.items() if key != POWERSHELL_FILES_KEY}
    return {**rest, POWERSHELL_FILES_KEY: kept} if kept else rest


def _startup_note(record: Mapping[str, Any], planned: PlannedChange) -> Dict[str, Any]:
    """Give the note on the startup file of a planned change, which on Windows is a profile script of PowerShell."""
    noted = _noted(record)
    return object_of(_powershell_notes(noted).get(planned.startup_file)) if planned.platform == WINDOWS else noted


def _with_startup_note(record: Mapping[str, Any], planned: PlannedChange, note: Dict[str, Any]) -> Dict[str, Any]:
    """Give the record's whole note with a new note on the startup file of a planned change."""
    if planned.platform != WINDOWS:
        return note
    noted = _noted(record)
    return _with_powershell_notes(noted, {**_powershell_notes(noted), planned.startup_file: note})


def _save_note(engine_root: Path, record: Dict[str, Any], note: Dict[str, Any]) -> List[str]:
    """Write the record with this note, or without one when it is empty, giving a line when it cannot be written."""
    if note:
        record[MACHINE_KEY] = note
    else:
        record.pop(MACHINE_KEY, None)
    try:
        write_record(engine_root, record)
    except OSError as error:
        return [f"the record of the change to the machine could not be written: {error}"]
    return []


def _shell_lines_of(planned: PlannedChange, keeps_path: bool) -> List[str]:
    """Give the lines that set the path, unless it already holds the folder by other means, the desktop variables, and the functions of the commands. A profile script of PowerShell gets only the functions."""
    if planned.platform == WINDOWS:
        return [powershell_alias(command) for command in planned.commands]
    lines: List[str] = []
    if keeps_path or not planned.path_held:
        lines.append(path_lines(Path(planned.bin_folder), planned.platform, "")[1])
    return lines + [export_line(name, value) for name, value in planned.desktops] + [shell_function(command) for command in planned.commands]


def _other_startup_file(noted: Mapping[str, Any], file: str) -> str:
    """Give the recorded startup file when it is not the file now used, however each is reached, or empty text."""
    recorded = noted.get(STARTUP_FILE_KEY, "")
    return recorded if recorded and real_path(recorded) != real_path(file) else ""


def _startup_change(planned: PlannedChange, noted: Mapping[str, Any]) -> StartupChange:
    """Work out the startup file's new text. Raises OSError or BrokenBlock."""
    before = read_startup_text(Path(planned.startup_file))
    other = _other_startup_file(noted, planned.startup_file)
    keeps_path = block_holds_path(before) or (bool(other) and block_holds_path(read_startup_text(Path(other))))
    block = _shell_lines_of(planned, keeps_path)
    if block:
        after = with_block(before, block)
    else:
        after = without_block(before, not other and bool(noted.get(ADDED_BREAK_KEY)))
    return StartupChange(before, after, block)


def _clear_startup_file(noted: Mapping[str, Any]) -> Tuple[List[str], List[str]]:
    """Remove the block from the recorded startup file. Give what was removed, and a line when it could not be."""
    file = Path(noted[STARTUP_FILE_KEY])
    try:
        text = read_startup_text(file)
        if block_span(text) is None:
            return [], []
        write_startup_text(file, without_block(text, bool(noted.get(ADDED_BREAK_KEY))), bool(noted.get(CREATED_KEY)))
    except (OSError, BrokenBlock) as error:
        return [], [f"{file} is left as it is: {error}"]
    return [f"the engine's block in {file}"], []


# CORE - STARTUP FILE CHANGE ---------------------------------------------------------------- #


def _planned_by_hand(planned: PlannedChange, environ: Mapping[str, str]) -> PlannedChange:
    """Plan for a shell that the engine does not know: the lines that the environment does not already answer, to be shown only. It gets no function, whose form differs between shells."""
    bare = replace(planned, commands=())
    missing = tuple((name, value) for name, value in bare.desktops if not (environ.get(name) and same_folder(environ[name], value)))
    lines = _shell_lines_of(replace(bare, desktops=missing), False)
    return replace(bare, lines=lines, needed=bool(lines), by_hand=True)


def _planned_startup(planned: PlannedChange, noted: Mapping[str, Any]) -> PlannedChange:
    """Plan the change of a startup file."""
    try:
        change = _startup_change(planned, noted)
        other = _other_startup_file(noted, planned.startup_file)
        left_behind = bool(other) and block_span(read_startup_text(Path(other))) is not None
        others = [f"line {number} of {planned.place} also sets {name}" for name, _value in planned.desktops for number in lines_that_set(change.after, name)]
    except (OSError, BrokenBlock) as error:
        return replace(planned, problem=f"{planned.place} is left as it is: {error}")
    lines = with_block("", change.block).splitlines() if change.block else []
    return replace(planned, lines=lines, needed=change.after != change.before or left_behind, others=others)


def _make_startup_change(engine_root: Path, planned: PlannedChange, record: Dict[str, Any]) -> List[str]:
    """Change the startup file and note it, clearing the block from a file used before."""
    noted = _startup_note(record, planned)
    file = Path(planned.startup_file)
    try:
        change = _startup_change(planned, noted)
        had_block = block_span(change.before) is not None
    except (OSError, BrokenBlock) as error:
        return [f"{file} is left as it is: {error}"]
    other = _other_startup_file(noted, planned.startup_file)
    same_file = bool(noted.get(STARTUP_FILE_KEY)) and not other
    if other:
        problems = _clear_startup_file(noted)[1]
        if problems:
            return problems
    note: Dict[str, Any] = {}
    if change.block:
        note = {
            STARTUP_FILE_KEY: planned.startup_file,
            CREATED_KEY: bool(noted.get(CREATED_KEY)) if had_block and same_file else not had_block and not file.exists(),
            ADDED_BREAK_KEY: bool(noted.get(ADDED_BREAK_KEY)) if had_block and same_file else not had_block and bool(change.before) and not change.before.endswith("\n"),
        }
    # The record is written first, so that no change goes unnoted
    lines = _save_note(engine_root, record, _with_startup_note(record, planned, note))
    if lines or change.after == change.before:
        return lines
    try:
        write_startup_text(file, change.after, same_file and bool(noted.get(CREATED_KEY)))
    except OSError as error:
        return [f"{file} was not written: {error}"]
    return []


# CORE - USER VALUES CHANGE ---------------------------------------------------------------- #


def _planned_values(planned: PlannedChange, noted: Mapping[str, Any]) -> PlannedChange:
    """Plan the change of the account's values on Windows."""
    try:
        plan = plan_user_values(UserValues(), planned.bin_folder, planned.desktops, planned.path_held, noted)
    except OSError as error:
        return replace(planned, problem=f"{USER_VALUES_PLACE} cannot be read: {error}")
    return replace(planned, lines=plan.lines, needed=bool(plan.writes), others=plan.others)


def _make_values_change(engine_root: Path, planned: PlannedChange, record: Dict[str, Any]) -> List[str]:
    """Write the account's values on Windows and note them."""
    store = UserValues()
    try:
        plan = plan_user_values(store, planned.bin_folder, planned.desktops, planned.path_held, _noted(record))
        lines = _save_note(engine_root, record, _with_powershell_notes(plan.note, _powershell_notes(_noted(record))))
        if not lines and plan.writes:
            store.write(plan.writes)
    except OSError as error:
        return [f"{USER_VALUES_PLACE} were not written: {error}"]
    return lines


def _take_back_on_windows(engine_root: Path, record: Dict[str, Any], noted: Mapping[str, Any]) -> Tuple[List[str], List[str]]:
    """Take back the account's values and the blocks in the profile scripts of PowerShell. A script that could not be cleared stays noted."""
    try:
        taken, left = take_back_user_values(UserValues(), noted)
    except OSError as error:
        return [], [f"{USER_VALUES_PLACE} were not changed: {error}"]
    uncleared: Dict[str, Any] = {}
    for file, file_note in _powershell_notes(noted).items():
        cleared, problems = _clear_startup_file(file_note)
        taken += cleared
        left += problems
        if problems:
            uncleared[file] = file_note
    return taken, left + _save_note(engine_root, record, _with_powershell_notes({}, uncleared))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def planned_change(
    engine_root: Path,
    machine: Machine,
    environ: Mapping[str, str],
    *,
    desktops: Sequence[Tuple[str, str]] = (),
    commands: Sequence[PlainCommand] = (),
    startup_file: Optional[Path] = None,
) -> PlannedChange:
    """Plan the change to the machine, writing nothing. A startup file that is given, or else recorded, wins over the shell's. On Windows, the commands are left to `planned_powershell_changes`."""
    record, problems = load_record(engine_root)
    noted = _noted(record or {})
    bin_folder = bin_folder_of(engine_root)
    path_held = on_path(bin_folder, environ.get("PATH", ""))
    planned = PlannedChange("", [], False, platform=machine.platform, bin_folder=str(bin_folder), desktops=tuple(desktops), commands=tuple(commands), path_held=path_held)
    if machine.platform == WINDOWS:
        planned = replace(planned, place=USER_VALUES_PLACE, commands=())
    else:
        file = startup_file or noted.get(STARTUP_FILE_KEY) or shell_startup_file(machine.home, machine.platform, environ)
        path = os.path.abspath(str(file)) if file else ""
        planned = replace(planned, place=path or UNKNOWN_SHELL_PLACE, startup_file=path)
    if record is None:
        return replace(planned, problem=problems[0])
    if machine.platform == WINDOWS:
        return _planned_values(planned, noted)
    return _planned_startup(planned, noted) if planned.startup_file else _planned_by_hand(planned, environ)


def planned_powershell_changes(engine_root: Path, files: Sequence[str], commands: Sequence[PlainCommand], *, keeps_others: bool = False) -> List[PlannedChange]:
    """Plan the change of each of these profile scripts of PowerShell, and of each noted one, whose block goes when it is not among them, unless the others are kept. Without a usable record, nothing is planned."""
    record, _problems = load_record(engine_root)
    if record is None:
        return []
    changes: List[PlannedChange] = []
    others = [] if keeps_others else _powershell_notes(_noted(record))
    for file in dict.fromkeys([*files, *others]):
        planned = PlannedChange(file, [], False, platform=WINDOWS, commands=tuple(commands) if file in files else (), startup_file=file)
        changes.append(_planned_startup(planned, _startup_note(record, planned)))
    return changes


def make_change(engine_root: Path, planned: PlannedChange) -> List[str]:
    """Make a planned change from what is on the machine now, and note it in the record. Give lines for problems."""
    if planned.problem:
        return [planned.problem]
    if planned.by_hand:
        return []
    record, lines = load_record(engine_root)
    if record is None:
        return lines
    if planned.platform == WINDOWS and not planned.startup_file:
        return _make_values_change(engine_root, planned, record)
    return _make_startup_change(engine_root, planned, record)


def take_back_changes(engine_root: Path, machine: Machine, environ: Mapping[str, str]) -> Tuple[List[str], List[str]]:
    """Take back what the record notes of the change to the machine. Give what was taken back, and lines for what was left."""
    record, lines = load_record(engine_root)
    if record is None:
        return [], lines
    noted = _noted(record)
    if not noted:
        return [], []
    if machine.platform == WINDOWS:
        return _take_back_on_windows(engine_root, record, noted)
    if not noted.get(STARTUP_FILE_KEY):
        return [], []
    taken, left = _clear_startup_file(noted)
    if left:
        return taken, left
    return taken, _save_note(engine_root, record, {})
