"""The settings file of the cold wrap's watcher, for the wiring of any brand: the options checked, the transcript reader handed for the brand, and the file written into this module's folder of the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from lib.files.python_file import load_python_file
from lib.forms.transcript_reader import transcript_reader_for
from lib.options.settings_file import OptionCheck, check_options

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_MODULE_FILE = Path(__file__).resolve().parents[2] / "utils" / "cold_wrap" / "cold_wrap_settings.py"
SECONDS_WANTED = "a number of seconds above zero"

# HELPERS ---------------------------------------------------------------- #


def settings_module():
    """Load the file that owns the form of the watcher's settings file."""
    return load_python_file(SETTINGS_MODULE_FILE, "session_wrap_cold_wrap_settings")


def report(context, message: str) -> None:
    """Report one wiring issue of this module."""
    context.issues.add(f"module {context.module}", message)


# CORE - WATCHER SETTINGS ---------------------------------------------------------------- #


def write_watcher_settings(context) -> Optional[Dict[str, Any]]:
    """Write the watcher's settings file and give its values, or give None after reporting why no cold wrap is wired."""
    form = settings_module()
    checked = check_options(context.options, {name: OptionCheck(check, SECONDS_WANTED) for name, check in form.OPTION_CHECKS.items()})
    reader, reader_problem = transcript_reader_for(context.handoffs, context.brand)
    for problem in checked.problems + ([reader_problem] if reader is None else []):
        report(context, f"{problem}, so no cold wrap is wired")
    if checked.problems or reader is None:
        return None
    values = {**checked.values, form.STATE_FOLDER: context.places.state_folder, form.TRANSCRIPT_READER: reader["path"]}
    context.writer.write(form.settings_path(context.module), form.render_cold_wrap_settings(values))
    return values
