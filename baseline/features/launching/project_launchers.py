"""A project's launchers: the files in a project folder that start the project's own engine on the project's own profile, for the agent's program and its desktop app, on every platform."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from baseline.features.launching.desktop import app_of
from baseline.features.launching.launch_facts import LaunchFacts
from baseline.features.launching.launcher_texts import CMD_SUFFIX
from baseline.features.launching.launchers import EXECUTABLE_MODE
from baseline.features.launching.machine import MAC, WINDOWS
from baseline.features.launching.project_launcher_texts import WRITTEN_NOTE, cmd_text, shell_text
from lib.files.files import write_whole
from lib.names.names import is_inside, relative_path

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class ProjectPaths:
    """The engine's and the profile's folders relative to the project folder, with `/` between their parts."""

    engine: str
    profile: str


class ProjectRefusal(Exception):
    """A reason that a project gets no launchers."""


# CONSTANTS ---------------------------------------------------------------- #

SHELL_SUFFIX = ".command"

CMD_MODE = 0o644

# HELPERS ---------------------------------------------------------------- #


def _path_in(folder: Path, inner: Path, label: str, *, same_counts: bool) -> str:
    """Give a folder's path relative to the project folder, or refuse when it is not inside."""
    if not is_inside(inner, folder, same_counts=same_counts):
        raise ProjectRefusal(f"the {label} {inner} is not inside the project folder {folder}, so a launcher there could not reach it on another machine")
    return relative_path(inner, folder)


def _is_written_by_engine(file: Path) -> bool:
    """Tell whether a file carries the note of a launcher that the engine wrote."""
    try:
        return WRITTEN_NOTE in file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False


# CORE - PROJECT LAUNCHERS ---------------------------------------------------------------- #


def project_paths(folder: Path, engine_root: Path, profile_folder: Path) -> ProjectPaths:
    """Give the paths that the launchers of a project folder hold, or refuse when the engine or the profile is not inside it."""
    return ProjectPaths(
        _path_in(folder, engine_root, "engine", same_counts=False),
        _path_in(folder, profile_folder, "profile", same_counts=True),
    )


def launcher_files(brand: str, facts: LaunchFacts, paths: ProjectPaths) -> Dict[str, str]:
    """Map each launcher file of a brand to its text: those of the agent's program, and those of its desktop app for each platform that the desktop facts serve."""
    platforms = (
        (SHELL_SUFFIX, shell_text, MAC),
        (CMD_SUFFIX, cmd_text, WINDOWS),
    )
    files: Dict[str, str] = {}
    for suffix, text_of, platform in platforms:
        has_app = bool(app_of(facts.desktop, platform))
        for kind, is_desktop, wanted in (("cli", False, True), ("desktop", True, has_app)):
            if wanted:
                name = f"launch_{brand}_{kind}"
                files[name + suffix] = text_of(name, paths.engine, paths.profile, brand, is_desktop)
    return files


def write_launcher(file: Path, text: str) -> Optional[str]:
    """Write one launcher with the mode of its kind, or give the line that says why a file of its name is left alone."""
    if os.path.lexists(file) and not _is_written_by_engine(file):
        return f"{file} was not written by the engine, so it is left alone; move it away and run this again"
    write_whole(file, text)
    file.chmod(EXECUTABLE_MODE if file.suffix == SHELL_SUFFIX else CMD_MODE)
    return None


def chmod_line(folder: Path, names: List[str]) -> Optional[str]:
    """Give the git call that marks the shell launchers as executable, which a file system of Windows cannot, or None when there is none."""
    shell_names = [name for name in names if name.endswith(SHELL_SUFFIX)]
    if not shell_names:
        return None
    quoted = " ".join(f'"{name}"' for name in shell_names)
    return f'git -C "{folder}" update-index --add --chmod=+x -- {quoted}'
