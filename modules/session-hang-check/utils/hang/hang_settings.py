"""The settings file of the hang check's watcher: its keys and their checks, its place in the wired folder, and the reading of it.

The wiring writes the file into this module's folder of the wired folder, and the watcher reads only it, so the watcher needs no other source for its waits, the state folder, and the transcript reader.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, Mapping, Optional

from lib.forms.handed import is_text
from lib.names.names import module_file_path
from lib.options.number_checks import is_positive_number
from lib.options.settings_file import STATE_FOLDER_KEY, TRANSCRIPT_READER_KEY, read_settings, render_settings

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_FILE_NAME = "hang-check.json"

GIVE_UP_SECONDS = "give_up_seconds"
HANG_SECONDS = "hang_seconds"
REPEAT_SECONDS = "repeat_seconds"

# The options of the module that the settings file carries, each with its check.
OPTION_CHECKS: Dict[str, Callable[[Any], bool]] = {
    GIVE_UP_SECONDS: is_positive_number,
    HANG_SECONDS: is_positive_number,
    REPEAT_SECONDS: is_positive_number,
}
# Every key of the settings file, each with its check.
SETTINGS_CHECKS: Dict[str, Callable[[Any], bool]] = {
    **OPTION_CHECKS,
    STATE_FOLDER_KEY: is_text,
    TRANSCRIPT_READER_KEY: is_text,
}

# CORE - SETTINGS FILE ---------------------------------------------------------------- #


def settings_path(module_key: str) -> str:
    """Give the path of the settings file in the wired folder, under the folder named for the module's key."""
    return module_file_path(module_key, SETTINGS_FILE_NAME)


def render_hang_settings(values: Mapping[str, Any]) -> str:
    """Render the settings file's text from its values."""
    return render_settings({key: values[key] for key in SETTINGS_CHECKS})


def read_hang_settings(wired_folder: Path, module_key: str) -> Optional[Dict[str, Any]]:
    """Read the settings file of this module in a wired folder, or give None when it is missing or not of its form."""
    return read_settings(Path(wired_folder) / settings_path(module_key), SETTINGS_CHECKS)
