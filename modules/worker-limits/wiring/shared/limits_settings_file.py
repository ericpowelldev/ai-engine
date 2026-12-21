"""Read connector: checks the options of the limits and writes the settings file that the limit scripts read, in the folder of the wired folder named for the module's entry, with the limits of each tier, the state folder, and the place of the transcript reader handed for the brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from types import ModuleType

from lib.files.python_file import load_python_file
from lib.forms.transcript_reader import transcript_reader_for

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_FORM_FILE = Path(__file__).resolve().parents[2] / "utils" / "limits" / "limit_settings.py"

# HELPERS ---------------------------------------------------------------- #


def limit_settings_form() -> ModuleType:
    """Load the file that owns the form of the settings file, which imports only the engine's library."""
    return load_python_file(SETTINGS_FORM_FILE, "worker_limits_limit_settings")


# VARIABLES ---------------------------------------------------------------- #

LIMIT_SETTINGS = limit_settings_form()

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_limits_settings(context) -> None:
    """Report each option that cannot be used, or a missing transcript reader for the brand, and otherwise write the settings file."""
    source = f"module {context.module}"
    problems = LIMIT_SETTINGS.options_problems(context.options)
    for problem in problems:
        context.issues.add(source, f"{problem}, so no limit is wired")
    reader, reader_problem = transcript_reader_for(context.handoffs, context.brand)
    if problems:
        return
    if reader is None:
        context.issues.add(source, f"{reader_problem}, so the soft token limit and the turn limit are not wired")
        return
    text = LIMIT_SETTINGS.render_limit_settings(context.options, context.places.state_folder, reader["path"])
    context.writer.write(LIMIT_SETTINGS.settings_path(context.module), text)
