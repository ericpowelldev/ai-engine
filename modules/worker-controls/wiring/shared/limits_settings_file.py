"""Read connector: checks the options of the limits and writes the settings file that the limit scripts read, in the folder of the wired folder named for the module's key, with the limits of each tier, the state folder, and the place of the transcript reader handed for the brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path

from lib.files.python_file import load_python_file
from lib.forms.transcript_reader import transcript_reader_for

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_FORM_FILE = Path(__file__).resolve().parents[2] / "utils" / "limits" / "limit_settings.py"

LIMIT_SETTINGS = load_python_file(SETTINGS_FORM_FILE, "worker_controls_limit_settings")

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_limits_settings(context) -> None:
    """Report each option of the wrong form, which takes its default, and a missing transcript reader for the brand, and otherwise write the settings file."""
    source = context.issues.module_source(context.module_key)
    checked = LIMIT_SETTINGS.checked_options(context.options, context.option_defaults)
    for problem in checked.problems:
        context.issues.add(source, problem)
    reader, reader_problem = transcript_reader_for(context.handoffs, context.brand)
    if reader is None:
        context.issues.add(source, f"{reader_problem}, so the soft token limit and the turn limit are not wired")
        return
    text = LIMIT_SETTINGS.render_limit_settings(checked.values, context.places.state_folder, reader["path"])
    context.writer.write(LIMIT_SETTINGS.settings_path(context.module_key), text)
