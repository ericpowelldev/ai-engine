"""The origin of a session: the folder it started in and the path of its transcript, kept in `origin.json` in the session's folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple, Optional

from lib.files.files import read_json_object, render_json_object, write_whole
from lib.forms.handed import text_of

# TYPES ---------------------------------------------------------------- #


class SessionOrigin(NamedTuple):
    """Where a session runs: the folder it started in, and the path of its transcript, empty when none was given."""

    folder: str
    transcript_path: str


# CONSTANTS ---------------------------------------------------------------- #

ORIGIN_FILE_NAME = "origin.json"
FOLDER_KEY = "folder"
TRANSCRIPT_PATH_KEY = "transcript_path"

# CORE - SESSION ORIGIN ---------------------------------------------------------------- #


def write_origin(session_folder: Path, origin: SessionOrigin) -> None:
    """Write a session's origin whole into its folder, raising OSError when it cannot be written."""
    values = {FOLDER_KEY: origin.folder, TRANSCRIPT_PATH_KEY: origin.transcript_path}
    write_whole(Path(session_folder) / ORIGIN_FILE_NAME, render_json_object(values))


def read_origin(session_folder: Path) -> Optional[SessionOrigin]:
    """Read the origin in a session's folder, or give None when the file is missing, damaged, or names no folder."""
    try:
        data = read_json_object(Path(session_folder) / ORIGIN_FILE_NAME)
    except (OSError, ValueError):
        return None
    folder = text_of(data, FOLDER_KEY)
    return SessionOrigin(folder, text_of(data, TRANSCRIPT_PATH_KEY)) if folder else None
