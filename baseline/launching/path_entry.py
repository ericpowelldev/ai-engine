"""The entry that puts the engine's launcher folder on the machine's path: added once, kept in the record, and removed again."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from baseline.file_names import ENGINE_BIN_FOLDER_NAME, LOCAL_FOLDER_NAME, RECORD_FILE_NAME
from baseline.launching import startup_file, windows_path
from baseline.profiles.known import read_record, write_record

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Machine:
    """The places of this machine that launching changes: its platform, the home folder, the login shell, and the runner of the Windows shell."""

    platform: str
    home: Path
    shell: str
    run: windows_path.PowerShellRunner


# CONSTANTS ---------------------------------------------------------------- #

# The platforms, as the engine names them
WINDOWS = "windows"
MAC = "mac"
LINUX = "linux"

# The environment's variables that name the home folder and the login shell
HOME_VARIABLE = "HOME"
WINDOWS_HOME_VARIABLE = "USERPROFILE"
SHELL_VARIABLE = "SHELL"

ZSH_FILE = ".zshrc"
BASH_FILE = ".bashrc"
ZSH_SUFFIX = "/zsh"

PATH_COMMENT = "# Put on the path by the engine's launching. Unwiring everything removes these two lines."

# The record's key for the path entry, and the kinds of entry
PATH_KEY = "path"
KIND_KEY = "kind"
CREATED_KEY = "created"
STARTUP_FILE_KIND = "startup_file"
USER_PATH_KIND = "user_path"
NAMED_BY_USER_KIND = "named_by_user"

# VARIABLES ---------------------------------------------------------------- #

python_platforms = {"Darwin": MAC, "Linux": LINUX, "Windows": WINDOWS}

# HELPERS ---------------------------------------------------------------- #


def machine_platform(system_name: str) -> str:
    """Name the platform for the system name that Python reports: Linux for one the engine does not know."""
    return python_platforms.get(system_name, LINUX)


def home_folder_of(environ: Mapping[str, str], platform: str) -> Optional[str]:
    """Give the home folder that the environment names: `USERPROFILE` first on Windows and `HOME` first elsewhere, then the other one, then the home of the user running the engine, or None when none is known."""
    order = (WINDOWS_HOME_VARIABLE, HOME_VARIABLE) if platform == WINDOWS else (HOME_VARIABLE, WINDOWS_HOME_VARIABLE)
    for name in order:
        if environ.get(name):
            return environ[name]
    found = os.path.expanduser("~")
    return None if found == "~" else found


def this_machine(environ: Mapping[str, str], system_name: str, home_folder: Optional[str] = None) -> Machine:
    """Describe this machine from an environment and the system name that Python reports, with the home folder given or else the one the environment names. Raises ValueError when no home folder is known."""
    platform = machine_platform(system_name)
    home = home_folder or home_folder_of(environ, platform)
    if not home:
        raise ValueError("the home folder is not known")
    return Machine(platform, Path(home), environ.get(SHELL_VARIABLE, ""), windows_path.run_powershell)


def bin_folder_of(engine_root: Path) -> Path:
    """Give the engine's launcher folder under a root."""
    return Path(engine_root) / LOCAL_FOLDER_NAME / ENGINE_BIN_FOLDER_NAME


def startup_file_for(machine: Machine) -> Path:
    """Pick the startup file under the home folder: `.zshrc` on macOS, and on Linux `.zshrc` when the shell is zsh, else `.bashrc`."""
    if machine.platform == WINDOWS:
        raise ValueError("Windows has no startup file")
    if machine.platform == LINUX and not machine.shell.endswith(ZSH_SUFFIX):
        return Path(machine.home) / BASH_FILE
    return Path(machine.home) / ZSH_FILE


def path_block(folder: str) -> str:
    """Build the two lines that put a folder last on the path."""
    return PATH_COMMENT + "\n" + startup_file.export_line("PATH", folder, keep_before="$PATH:")


def load_record(engine_root: Path) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """Read the record, or give None with a line when it cannot be read, so that nothing recorded is written over."""
    try:
        return read_record(engine_root), []
    except (OSError, ValueError) as error:
        return None, [f"{RECORD_FILE_NAME} cannot be read, so nothing outside the engine is changed: {error}"]


def startup_entry(file: Path, block: str) -> Dict[str, Any]:
    """Append a block to a startup file and give the entry to record, with whether the append created the file."""
    created = not (file.exists() or file.is_symlink())
    return {KIND_KEY: STARTUP_FILE_KIND, "file": str(file), "block": startup_file.append_block(file, block), CREATED_KEY: created}


def remove_startup_entry(entry: Dict[str, Any]) -> List[str]:
    """Remove a recorded block from its startup file, giving the line that names its lines when the block was edited."""
    if startup_file.remove_block(Path(entry["file"]), entry["block"], bool(entry.get(CREATED_KEY))) == startup_file.EDITED:
        return [startup_file.by_hand_note(entry["file"], entry["block"])]
    return []


def _startup_entry(folder: str, machine: Machine) -> Dict[str, Any]:
    """Append the block to the startup file and give the entry to record. A line of another form that names the folder is the architect's own, recorded as such and left alone."""
    file = startup_file_for(machine)
    block = path_block(folder)
    if startup_file.names_folder(file, folder) and not startup_file.holds_block(file, block):
        return {KIND_KEY: NAMED_BY_USER_KIND}
    return startup_entry(file, block)


def _windows_entry(folder: str, machine: Machine) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """Add the folder to the user's Path and give the entry to record, or none with the line that says why."""
    outcome, detail = windows_path.add_entry(folder, machine.run)
    if outcome == windows_path.REFUSED:
        return None, [detail]
    if outcome == windows_path.NAMED:
        return {KIND_KEY: NAMED_BY_USER_KIND}, []
    return {KIND_KEY: USER_PATH_KIND, "entry": detail}, []


# CORE - PATH ENTRY ---------------------------------------------------------------- #


def put_on_path(record: Dict[str, Any], bin_folder: Path, machine: Machine) -> List[str]:
    """Put the folder on the machine's path once, keeping the entry in the record given. A recorded entry is left as it is, and a failure is a line with nothing recorded."""
    if record.get(PATH_KEY):
        return []
    try:
        if machine.platform == WINDOWS:
            entry, lines = _windows_entry(str(bin_folder), machine)
        else:
            entry, lines = _startup_entry(str(bin_folder), machine), []
    except (OSError, subprocess.SubprocessError) as error:
        return [f"{bin_folder} was not put on the machine's path: {error}"]
    if entry is not None:
        record[PATH_KEY] = entry
    return lines


def take_off_path(record: Dict[str, Any], run: windows_path.PowerShellRunner) -> List[str]:
    """Take the recorded entry off the machine's path and drop it from the record given. A startup file whose block was edited keeps its lines, with a line that names them, and an entry that cannot be taken off stays in the record, with a line."""
    entry = record.pop(PATH_KEY, None)
    if not entry:
        return []
    kind = entry.get(KIND_KEY)
    try:
        if kind == STARTUP_FILE_KIND:
            return remove_startup_entry(entry)
        if kind == USER_PATH_KIND:
            windows_path.remove_entry(entry["entry"], run)
    except (OSError, subprocess.SubprocessError) as error:
        record[PATH_KEY] = entry
        return [f"the entry on the machine's path was not taken off, so the record keeps it: {error}"]
    return []


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def add_path_entry(engine_root: Path, machine: Machine) -> List[str]:
    """Put the engine's launcher folder on the machine's path once, and record it."""
    record, lines = load_record(engine_root)
    if record is None or record.get(PATH_KEY):
        return lines
    lines = put_on_path(record, bin_folder_of(engine_root), machine)
    if record.get(PATH_KEY):
        write_record(engine_root, record)
    return lines


def remove_path_entry(engine_root: Path, run: windows_path.PowerShellRunner) -> List[str]:
    """Take the recorded entry off the machine's path, and drop it from the record."""
    record, lines = load_record(engine_root)
    if record is None or not record.get(PATH_KEY):
        return lines
    lines = take_off_path(record, run)
    write_record(engine_root, record)
    return lines
