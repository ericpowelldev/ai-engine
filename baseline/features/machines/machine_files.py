"""Read, match, fill, and write the machine files of a process folder, `machines/<machine name>.json`: what each machine states for the envs of its profiles."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.profiles.env_file import EnvValue
from baseline.file_names import MACHINES_FOLDER_NAME
from lib.files.files import read_json_object_or_problem, render_json_object, write_whole
from lib.names.names import is_valid_path_name

# TYPES ---------------------------------------------------------------- #


@dataclass
class MachineFile:
    """One machine file: its path, its name without `.json`, and its object as read, so that unknown fields and the order survive a write."""

    path: str
    name: str
    data: dict

    def _text(self, field_name: str) -> str:
        """Give a text field, or an empty text."""
        value = self.data.get(field_name)
        return value if isinstance(value, str) else ""

    @property
    def host(self) -> str:
        """Give the host name of the machine."""
        return self._text(HOST_FIELD)

    @property
    def cloud_profile(self) -> str:
        """Give the name of the profile of the agent's cloud sessions."""
        return self._text(CLOUD_PROFILE_FIELD)

    @property
    def desktop_app_profile(self) -> str:
        """Give the name of the profile of the agent's desktop app."""
        return self._text(DESKTOP_APP_PROFILE_FIELD)

    @property
    def envs(self) -> Dict[str, EnvValue]:
        """Give the usable values that hold for every profile."""
        return _values_of(self.data.get(ENVS_FIELD))

    @property
    def profiles(self) -> Dict[str, Dict[str, EnvValue]]:
        """Give the usable values of each entry of `profiles`."""
        return {name: _values_of(part) for name, part in _object_of(self.data.get(PROFILES_FIELD)).items()}


# CONSTANTS ---------------------------------------------------------------- #

MACHINE_FILE_SUFFIX = ".json"

# The fields of a machine file
HOST_FIELD = "host"
DESCRIPTION_FIELD = "description"
SSH_FIELD = "ssh"
CLOUD_PROFILE_FIELD = "cloud_profile"
DESKTOP_APP_PROFILE_FIELD = "desktop_app_profile"
ENVS_FIELD = "envs"
PROFILES_FIELD = "profiles"

TEXT_FIELDS = (HOST_FIELD, DESCRIPTION_FIELD, SSH_FIELD, CLOUD_PROFILE_FIELD, DESKTOP_APP_PROFILE_FIELD)

# HELPERS ---------------------------------------------------------------- #


def _is_value(value: Any) -> bool:
    """Tell whether a value can be that of an env: a text, a number, true, or false."""
    return isinstance(value, (str, int, float))


def _object_of(value: Any) -> dict:
    """Give a value that is an object, or an empty one."""
    return value if isinstance(value, dict) else {}


def _values_of(part: Any) -> Dict[str, EnvValue]:
    """Give the usable values of `envs` or of one entry of `profiles`."""
    return {name: value for name, value in _object_of(part).items() if _is_value(value)}


def _short_host(host: str) -> str:
    """Give a host name up to its first dot, its case folded."""
    return host.split(".", 1)[0].casefold()


def _machines_folder(process_folder: str) -> str:
    """Give the folder of the machine files of a process folder."""
    return os.path.join(str(process_folder), MACHINES_FOLDER_NAME)


# CORE - MACHINE FILE READING ---------------------------------------------------------------- #


def _part_problems(part: Any, label: str) -> List[str]:
    """List what is wrong with `envs` or one entry of `profiles`."""
    if not isinstance(part, dict):
        return [f"{label} is not an object, so it is ignored"]
    return [f"{label}: the value of {name} is not a text, a number, true, or false, so it is ignored" for name, value in part.items() if not _is_value(value)]


def _problems_of(data: dict) -> List[str]:
    """List what is wrong with the object of a machine file."""
    problems: List[str] = []
    for key, value in data.items():
        if key in TEXT_FIELDS:
            if not isinstance(value, str):
                problems.append(f"{key} is not a text, so it is ignored")
        elif key == ENVS_FIELD:
            problems.extend(_part_problems(value, key))
        elif key == PROFILES_FIELD:
            if not isinstance(value, dict):
                problems.append(f"{key} is not an object, so it is ignored")
                continue
            for name, part in value.items():
                problems.extend(_part_problems(part, f"{key}.{name}"))
        else:
            problems.append(f"{key} is not a field of the file, so it is ignored")
    return problems


def read_machine_files(process_folder: str) -> Tuple[List[MachineFile], List[str]]:
    """Read every machine file of a process folder, in name order, and give a line for each problem. An unreadable file is left out."""
    files: List[MachineFile] = []
    problems: List[str] = []
    for path in sorted(Path(_machines_folder(process_folder)).glob(f"*{MACHINE_FILE_SUFFIX}"), key=lambda found: found.stem):
        data, problem = read_json_object_or_problem(path)
        if data is None:
            problems.append(f"{path}: {problem}")
            continue
        files.append(MachineFile(str(path), path.stem, data))
        problems.extend(f"{path}: {found}" for found in _problems_of(data))
    return files, problems


def machine_of_host(files: Sequence[MachineFile], host: str) -> Optional[MachineFile]:
    """Give the file of a host, ignoring case and everything after the first dot, or None."""
    wanted = _short_host(host)
    return next((machine for machine in files if wanted and _short_host(machine.host) == wanted), None)


def new_machine_file(process_folder: str, name: str, host: str) -> MachineFile:
    """Give a new machine file in memory, raising ValueError for a bad name or a name whose file exists."""
    if not is_valid_path_name(name):
        raise ValueError(f"the machine name {name!r} must be lowercase letters and digits joined by single hyphens")
    path = os.path.join(_machines_folder(process_folder), name + MACHINE_FILE_SUFFIX)
    if os.path.exists(path):
        raise ValueError(f"{path} exists already")
    return MachineFile(path, name, {HOST_FIELD: host})


# CORE - MACHINE FILE VALUES ---------------------------------------------------------------- #


def stated_value(machine: MachineFile, chain: Sequence[str], name: str) -> Optional[EnvValue]:
    """Give the value for a profile, whose chain lists its name and then those it extends, nearest first, or None when none is stated."""
    profiles = machine.profiles
    for part in [*(profiles.get(profile_name, {}) for profile_name in chain), machine.envs]:
        if name in part:
            return part[name]
    return None


def _writable_part(holder: dict, key: str) -> dict:
    """Give the object under a key, putting an empty one there when it holds none."""
    if not isinstance(holder.get(key), dict):
        holder[key] = {}
    return holder[key]


def set_value(machine: MachineFile, name: str, value: EnvValue, profile_name: Optional[str] = None) -> None:
    """Set a value for one profile, or for all, which removes it from every entry of `profiles`. No secret may be given."""
    if profile_name is not None:
        _writable_part(_writable_part(machine.data, PROFILES_FIELD), profile_name)[name] = value
        return
    _writable_part(machine.data, ENVS_FIELD)[name] = value
    entries = _object_of(machine.data.get(PROFILES_FIELD))
    for entry_name, part in list(entries.items()):
        if isinstance(part, dict) and name in part:
            del part[name]
            if not part:
                del entries[entry_name]


def _is_one_value(values: Sequence[Any]) -> bool:
    """Tell whether all values are equal and of one type, so that 1 and true differ."""
    return len({(type(value), str(value)) for value in values}) == 1


def take_in_values(machine: MachineFile, values_by_profile: Mapping[str, Mapping[str, EnvValue]]) -> None:
    """Add the values of profiles that the file does not state, into `envs` when all that state a name agree, else under each. A stated value never changes. No secret may be given."""
    for name in dict.fromkeys(name for values in values_by_profile.values() for name in values):
        entries = _object_of(machine.data.get(PROFILES_FIELD))
        missing = {profile: values[name] for profile, values in values_by_profile.items() if name in values and name not in _object_of(entries.get(profile))}
        if not missing or name in _object_of(machine.data.get(ENVS_FIELD)):
            continue
        stated = [part[name] for part in machine.profiles.values() if name in part]
        if _is_one_value([*stated, *(values[name] for values in values_by_profile.values() if name in values)]):
            _writable_part(machine.data, ENVS_FIELD)[name] = next(iter(missing.values()))
            continue
        for profile, value in missing.items():
            set_value(machine, name, value, profile)


# CORE - MACHINE FILE WRITING ---------------------------------------------------------------- #


def write_machine_file(machine: MachineFile) -> bool:
    """Write a machine file whole, creating the folder, only when its object differs from the one on disk, and tell whether it wrote. No secret may be in it."""
    text = render_json_object(machine.data)
    path = Path(machine.path)
    on_disk, _ = read_json_object_or_problem(path)
    if on_disk is not None and render_json_object(on_disk) == text:
        return False
    write_whole(path, text, follow_link=True, keep_mode=True)
    return True
