"""The account's environment variables on Windows: the registry behind a small object, the changes that put the launcher folder on the account's path and set the variables of the desktop apps, and taking them back."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

# TYPES ---------------------------------------------------------------- #

# A value of the registry with its type, and None for a value to delete
Value = Tuple[str, int]
Writes = Dict[str, Optional[Value]]


@dataclass(frozen=True)
class UserValuesPlan:
    """What to write, the lines that show the result, what the record notes, and the variables whose other value is replaced."""

    writes: Writes
    lines: List[str]
    note: Dict[str, Any]
    others: List[str]


# CONSTANTS ---------------------------------------------------------------- #

PATH_NAME = "Path"
ENTRY_SEPARATOR = ";"

# The registry's types of a text value
REG_SZ = 1
REG_EXPAND_SZ = 2

# The keys of the record's note
PATH_ENTRY_KEY = "path_entry"
VARIABLES_KEY = "variables"

ENVIRONMENT_KEY = "Environment"
HWND_BROADCAST = 0xFFFF
WM_SETTINGCHANGE = 0x001A
SMTO_ABORTIFHUNG = 0x0002
BROADCAST_TIMEOUT_MILLISECONDS = 5000

# HELPERS ---------------------------------------------------------------- #


def _same_entry(first: str, second: str) -> bool:
    """Tell whether two path entries name one folder, without case and without a trailing slash."""
    return first.rstrip("\\/").lower() == second.rstrip("\\/").lower()


def _without_entry(value: str, entry: str) -> str:
    """Give a path value without an entry, every other one as it was."""
    return ENTRY_SEPARATOR.join(kept for kept in value.split(ENTRY_SEPARATOR) if not _same_entry(kept, entry))


def _plan_path(store: UserValues, folder: str, held: bool, noted: str, writes: Writes, note: Dict[str, Any]) -> List[str]:
    """Plan the account's path: the launcher folder at the end, and a recorded older folder removed."""
    current, kind = store.read(PATH_NAME) or ("", REG_EXPAND_SZ)
    value = _without_entry(current, noted) if noted and not _same_entry(noted, folder) else current
    present = any(_same_entry(entry, folder) for entry in value.split(ENTRY_SEPARATOR))
    added = not present and (bool(noted) or not held)
    if added:
        separator = ENTRY_SEPARATOR if value and not value.endswith(ENTRY_SEPARATOR) else ""
        value += separator + folder
    if value != current:
        writes[PATH_NAME] = (value, kind)
    if added or (present and noted and _same_entry(noted, folder)):
        note[PATH_ENTRY_KEY] = folder
    return [f"{PATH_NAME} holds {folder}"] if added or present else []


def _plan_variables(store: UserValues, desktops: Sequence[Tuple[str, str]], noted: Mapping[str, str], writes: Writes, note: Dict[str, Any], others: List[str]) -> List[str]:
    """Plan the desktop variables, and delete each recorded one that is no longer wanted and still holds what was written."""
    wanted = dict(desktops)
    for name, written in noted.items():
        old = None if name in wanted else store.read(name)
        if old is not None and old[0] == written:
            writes[name] = None
    ours: Dict[str, str] = {}
    for name, value in wanted.items():
        current = store.read(name)
        changed = current is None or current[0] != value
        if changed:
            writes[name] = (value, current[1] if current else REG_SZ)
            if current and current[0] != noted.get(name):
                others.append(f"{name} has another value now, which is replaced")
        if changed or noted.get(name) == value:
            ours[name] = value
    if ours:
        note[VARIABLES_KEY] = ours
    return [f"{name}={value}" for name, value in wanted.items()]


# CORE - REGISTRY ---------------------------------------------------------------- #


class UserValues:
    """The values under `HKEY_CURRENT_USER\\Environment`. `winreg` and `ctypes` are imported only when used."""

    def read(self, name: str) -> Optional[Value]:
        """Give a value unexpanded with its type, or None when there is none."""
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ENVIRONMENT_KEY) as key:
                value, kind = winreg.QueryValueEx(key, name)
        except FileNotFoundError:
            return None
        return value, kind

    def write(self, writes: Writes) -> None:
        """Write or delete each value, then tell the running programs."""
        import winreg

        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, ENVIRONMENT_KEY, 0, winreg.KEY_SET_VALUE) as key:
            for name, value in writes.items():
                if value is None:
                    winreg.DeleteValue(key, name)
                else:
                    winreg.SetValueEx(key, name, 0, value[1], value[0])
        self._announce()

    def _announce(self) -> None:
        """Broadcast that the environment changed, so that a new terminal sees it."""
        import ctypes

        ctypes.windll.user32.SendMessageTimeoutW(HWND_BROADCAST, WM_SETTINGCHANGE, 0, ctypes.c_wchar_p(ENVIRONMENT_KEY), SMTO_ABORTIFHUNG, BROADCAST_TIMEOUT_MILLISECONDS, None)


# CORE - USER VALUES ---------------------------------------------------------------- #


def plan_user_values(store: UserValues, folder: str, desktops: Sequence[Tuple[str, str]], held: bool, noted: Mapping[str, Any]) -> UserValuesPlan:
    """Plan the account's values from what the registry holds and what the record notes. `held` says that the path already has the folder."""
    writes: Writes = {}
    note: Dict[str, Any] = {}
    others: List[str] = []
    lines = _plan_path(store, folder, held, noted.get(PATH_ENTRY_KEY, ""), writes, note)
    lines += _plan_variables(store, desktops, noted.get(VARIABLES_KEY, {}), writes, note, others)
    return UserValuesPlan(writes, lines, note, others)


def take_back_user_values(store: UserValues, noted: Mapping[str, Any]) -> Tuple[List[str], List[str]]:
    """Remove what the record notes. Give what was taken back, and a line for each variable changed since."""
    writes: Writes = {}
    taken: List[str] = []
    left: List[str] = []
    entry = noted.get(PATH_ENTRY_KEY)
    current = store.read(PATH_NAME)
    if entry and current is not None:
        value = _without_entry(current[0], entry)
        if value != current[0]:
            writes[PATH_NAME] = (value, current[1]) if value else None
            taken.append(f"{entry} from the account's {PATH_NAME}")
    for name, written in noted.get(VARIABLES_KEY, {}).items():
        found = store.read(name)
        if found is not None and found[0] == written:
            writes[name] = None
            taken.append(f"the account's variable {name}")
        elif found is not None:
            left.append(f"the account's variable {name} changed since it was written, so it is left")
    if writes:
        store.write(writes)
    return taken, left
