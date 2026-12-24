"""The process folder: find the profiles under it, and give it the folders and the ignore file that it lacks."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import List

from baseline.file_names import LOCAL_FOLDER_NAME, MODULES_FOLDER_NAME, PROFILE_FILE_NAME, PROFILES_FOLDER_NAME, TEMPLATES_FOLDER_NAME
from lib.files.files import write_whole
from lib.names.names import is_inside, same_folder

# CONSTANTS ---------------------------------------------------------------- #

TEMPLATE_PARTS = (TEMPLATES_FOLDER_NAME, "process-folder")
IGNORE_FILE_NAME = ".gitignore"
ENGINE_COMMENT = "# The engine, which is a git repo of its own"

# HELPERS ---------------------------------------------------------------- #


def _patterns_of(text: str) -> List[str]:
    """List the patterns of an ignore file, without its comments and empty lines."""
    lines = (line.strip() for line in text.splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def _wanted_ignore_text(folder: Path, engine_root: Path) -> str:
    """Give the template's ignore file, with the engine's folder when that lies inside the process folder."""
    text = engine_root.joinpath(*TEMPLATE_PARTS, IGNORE_FILE_NAME).read_text(encoding="utf-8")
    if not is_inside(engine_root, folder, same_counts=False):
        return text
    engine = Path(os.path.relpath(os.path.realpath(engine_root), os.path.realpath(folder))).as_posix()
    return f"{text}\n{ENGINE_COMMENT}\n/{engine}/\n"


def with_missing_patterns(text: str, wanted: str) -> str:
    """Give an ignore file's text with each wanted pattern that it lacks added at its end. A slash at either end of a pattern makes no other pattern."""
    held = {pattern.strip("/") for pattern in _patterns_of(text)}
    missing = [pattern for pattern in _patterns_of(wanted) if pattern.strip("/") not in held]
    if not missing:
        return text
    start = text if not text or text.endswith("\n") else text + "\n"
    return start + "\n".join(missing) + "\n"


def _write_ignore_file(folder: Path, engine_root: Path) -> None:
    """Write the ignore file of a process folder, or add the patterns that the one there lacks."""
    file = folder / IGNORE_FILE_NAME
    wanted = _wanted_ignore_text(folder, engine_root)
    if not file.exists():
        write_whole(file, wanted)
        return
    before = file.read_bytes().decode("utf-8", "surrogateescape")
    after = with_missing_patterns(before, wanted)
    if after != before:
        write_whole(file, after, follow_link=True, keep_mode=True, keep_stray_bytes=True)


# CORE - PROCESS FOLDER ---------------------------------------------------------------- #


def find_profile_folders(folder: str, engine_root: Path) -> List[str]:
    """List each folder under a folder, itself included, that holds a `profile.json`, in sorted order. A `.local/` folder and an engine's root below the folder are never entered, and links to folders are not followed."""
    engine_name = os.path.basename(os.path.realpath(engine_root)).casefold()
    found: List[str] = []
    for current, folders, files in os.walk(os.path.abspath(folder)):
        folders[:] = sorted(
            name
            for name in folders
            if name != LOCAL_FOLDER_NAME and not (name.casefold() == engine_name and same_folder(os.path.join(current, name), engine_root))
        )
        if PROFILE_FILE_NAME in files:
            found.append(current)
    return found


def create_process_folder(folder: Path, engine_root: Path) -> None:
    """Make the folder of the profiles, the folder of the modules, and the ignore file of a process folder, each only where it is missing. Raises OSError when one cannot be made."""
    for name in (PROFILES_FOLDER_NAME, MODULES_FOLDER_NAME):
        (folder / name).mkdir(parents=True, exist_ok=True)
    _write_ignore_file(folder, engine_root)
