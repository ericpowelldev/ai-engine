"""Read connector: writes the usage settings file that the usage scripts read, in the module's folder of the wired folder, with the ledger's folder, which is the module's data folder, the sessions folder, the place of the transcript reader handed for the brand, the labels of the profile and the project, and the starting flow handed."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.starting_flow import handed_starting_flow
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
    ledger = context.places.data_folder(context.module_key)
    project = context.project_profile.name if context.project_profile is not None else ""
    starting_flow, flow_problems = handed_starting_flow(context.handoffs)
    for flow_problem in flow_problems:
        add_issue(context, f"{flow_problem}, so it is left out")
    text = usage_settings.render_usage_settings(ledger, context.places.sessions_folder, reader["path"], context.profile.name, project, starting_flow)
    context.writer.write(context.places.wired_module_file(context.module_key, usage_settings.SETTINGS_FILE_NAME), text)
