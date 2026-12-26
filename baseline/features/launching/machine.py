"""This machine as launching sees it: its platform and home folder, and the engine's launcher folder and record."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

from baseline.file_names import ENGINE_BIN_FOLDER_NAME, LOCAL_FOLDER_NAME

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Machine:
    """The places of this machine that launching uses: its platform and the home folder."""

    platform: str
    home: Path


# CONSTANTS ---------------------------------------------------------------- #

# The platforms, as the engine names them
WINDOWS = "windows"
MAC = "mac"
LINUX = "linux"

# The environment's variables that name the home folder
HOME_VARIABLE = "HOME"
WINDOWS_HOME_VARIABLE = "USERPROFILE"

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


def running_platform() -> str:
    """Name the platform that this process runs on."""
    return machine_platform(platform.system())


def this_machine(environ: Mapping[str, str], system_name: Optional[str] = None) -> Machine:
    """Describe this machine from an environment and a system name as Python reports it, else the one of this process. Raises ValueError when no home folder is known."""
    machine_kind = running_platform() if system_name is None else machine_platform(system_name)
    home = home_folder_of(environ, machine_kind)
    if not home:
        raise ValueError("the home folder is not known")
    return Machine(machine_kind, Path(home))


def bin_folder_of(engine_root: Path) -> Path:
    """Give the engine's launcher folder under a root."""
    return Path(engine_root) / LOCAL_FOLDER_NAME / ENGINE_BIN_FOLDER_NAME
