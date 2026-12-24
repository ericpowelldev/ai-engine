"""Read connector: checks the limits of the workers and writes the settings file that the limit scripts read, in the module's folder of the wired folder, with the limits of each tier and of a brief, the sessions folder, and the place of the transcript reader handed for the brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.transcript_reader import transcript_reader_for
from lib.options.settings_file import add_issue, read_options

from ... import limit_settings as LIMIT_SETTINGS

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_limits_settings(context) -> None:
    """Report each option and limit of the wrong form, which takes its default, and a missing transcript reader for the brand, and write the settings file. Without a reader, only the check of a brief reads the file, so it is written only while that check is on."""
    options = read_options(context, LIMIT_SETTINGS.OPTION_CHECKS, group=LIMIT_SETTINGS.OPTION_GROUP)
    tiers = LIMIT_SETTINGS.read_tier_limits(context)
    headroom_percent = LIMIT_SETTINGS.read_headroom(context)
    reader, reader_problem = transcript_reader_for(context.handoffs, context.brand)
    if reader is None:
        add_issue(context, f"{reader_problem}, so the soft token limit and the turn limit are not wired")
        if not options[LIMIT_SETTINGS.BRIEF_OPTION]:
            return
    brief_limit = context.limits[LIMIT_SETTINGS.LIMIT_GROUP][LIMIT_SETTINGS.BRIEF_LIMIT]
    text = LIMIT_SETTINGS.render_limit_settings(tiers, headroom_percent, brief_limit, context.places.sessions_folder, reader["path"] if reader else None)
    context.writer.write(context.places.wired_module_file(context.module_key, LIMIT_SETTINGS.SETTINGS_FILE_NAME), text)
