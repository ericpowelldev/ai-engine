"""Writing the wrap's settings file into the module's folder of the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.transcript_reader import transcript_reader_for
from lib.options.settings_file import TRANSCRIPT_READER_KEY, read_options, render_settings

from ... import wrap_settings

# CORE - SETTINGS WRITING ---------------------------------------------------------------- #


def write_wrap_settings(context) -> None:
    """Write the wrap's settings file from its options, with the path of the transcript reader handed for the brand when there is one. An option of the wrong form takes its default, with a wiring issue."""
    values = read_options(context, wrap_settings.OPTION_CHECKS, group=wrap_settings.OPTION_GROUP)
    reader, _problem = transcript_reader_for(context.handoffs, context.brand)
    if reader is not None:
        values[TRANSCRIPT_READER_KEY] = reader["path"]
    context.writer.write(context.places.wired_module_file(context.module_key, wrap_settings.SETTINGS_FILE_NAME), render_settings(values))
