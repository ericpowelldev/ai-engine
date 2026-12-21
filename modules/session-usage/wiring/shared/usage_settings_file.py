"""Read connector: writes the usage settings file that the usage scripts read, in the folder of the wired folder named for the module's entry, with the ledger's folder in the profile's module data, the state folder, the place of the transcript reader handed for the brand, and the labels of the profile and the project."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from types import ModuleType

from lib.files.python_file import load_python_file
from lib.forms.transcript_reader import transcript_reader_for

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_FORM_FILE = Path(__file__).resolve().parents[2] / "utils" / "ledger" / "usage_settings.py"

# HELPERS ---------------------------------------------------------------- #


def usage_settings_form() -> ModuleType:
    """Load the file that owns the form of the settings file, which imports only the engine's library and one name of the baseline."""
    return load_python_file(SETTINGS_FORM_FILE, "session_usage_usage_settings")


# VARIABLES ---------------------------------------------------------------- #

USAGE_SETTINGS = usage_settings_form()

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_usage_settings(context) -> None:
    """Write the settings file, or report that no transcript reader is handed for the brand, so that the ledger is not wired."""
    reader, problem = transcript_reader_for(context.handoffs, context.brand)
    if reader is None:
        context.issues.add(f"module {context.module}", f"{problem}, so the usage ledger is not wired")
        return
    ledger = USAGE_SETTINGS.ledger_folder_of(context.places.module_data_folder, context.module)
    project = context.project_profile.name if context.project_profile is not None else ""
    text = USAGE_SETTINGS.render_usage_settings(ledger, context.places.state_folder, reader["path"], context.profile.name, project)
    context.writer.write(USAGE_SETTINGS.settings_path(context.module), text)
