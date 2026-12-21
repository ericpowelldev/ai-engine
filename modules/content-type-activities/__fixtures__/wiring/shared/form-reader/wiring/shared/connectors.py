"""Connectors file of a fixture module that reads the forms a content-type module hands to other modules, and writes them into the wired folder for a test to read."""

# IMPORTS ---------------------------------------------------------------- #

from lib.files.files import render_json_object

# CONSTANTS ---------------------------------------------------------------- #

READ_FORMS = ("entry_metadata", "orientation_report_part", "worker_part")
HANDED_FILE = "form-reader/handed.json"

# CORE - LAST CONNECTOR ---------------------------------------------------------------- #


def record_handed_forms(context) -> None:
    """Write every value handed under each read form, by the form's name."""
    context.writer.write(HANDED_FILE, render_json_object({name: context.handoffs.get(name) for name in READ_FORMS}))


# EXPORTS ---------------------------------------------------------------- #

LAST = [record_handed_forms]
