"""The settings file of the hang check's watcher: its name and the options that it carries, each with its check.

The wiring writes the file into this module's folder of the wired folder, and the watcher reads only it, so the watcher needs no other source for its waits, the sessions folder, and the transcript reader.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Callable, Dict

from lib.options.number_checks import is_positive_number
from lib.sessions.watchers import GIVE_UP_SECONDS

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_FILE_NAME = "hang-check.json"

HANG_SECONDS = "hang_seconds"
REPEAT_SECONDS = "repeat_seconds"

# The group of the module's options that holds those of the hang check.
OPTION_GROUP = "hang_check"

# The options of the module that the settings file carries, each with its check.
OPTION_CHECKS: Dict[str, Callable[[Any], bool]] = {
    GIVE_UP_SECONDS: is_positive_number,
    HANG_SECONDS: is_positive_number,
    REPEAT_SECONDS: is_positive_number,
}
