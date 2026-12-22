"""Read connector: writes the usage settings file that the usage scripts read, in the module's folder of the wired folder, with the ledger's folder in the profile's module data, the state folder, the place of the transcript reader handed for the brand, and the labels of the profile and the project."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.transcript_reader import transcript_reader_for
from lib.options.settings_file import add_issue

from ... import usage_settings

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_usage_settings(context) -> None:
    """Write the settings file, or report that no transcript reader is handed for the brand, so that the ledger is not wired."""
    reader, problem = transcript_reader_for(context.handoffs, context.brand)
    if reader is None:
        add_issue(context, f"{problem}, so the usage ledger is not wired")
        return
    ledger = usage_settings.ledger_folder_of(context.places.module_data_folder, context.module_key)
    project = context.project_profile.name if context.project_profile is not None else ""
    text = usage_settings.render_usage_settings(ledger, context.places.state_folder, reader["path"], context.profile.name, project)
    context.writer.write(context.places.wired_module_file(context.module_key, usage_settings.SETTINGS_FILE_NAME), text)
