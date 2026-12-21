"""The settings file of the flow scripts, for the wiring of any brand: the option `default_flow` checked against the routed flows, and the file written into this module's folder of the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Set

from lib.files.python_file import load_python_file

from .flow_selection import CONTENT_TYPE, main_flows

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_MODULE_FILE = Path(__file__).resolve().parents[2] / "utils" / "flows" / "flow_settings.py"
DEFAULT_FLOW_OPTION = "default_flow"

# HELPERS ---------------------------------------------------------------- #


def settings_module():
    """Load the file that owns the form of the settings file."""
    return load_python_file(SETTINGS_MODULE_FILE, "content_type_flows_flow_settings")


def report(context, message: str) -> None:
    """Report one wiring issue of this module."""
    context.issues.add(f"module {context.module}", message)


def checked_default_flow(context, known_flows: Set[str]) -> str:
    """Give the option `default_flow`, or an empty text after reporting that it is no name of a known flow."""
    value = context.options.get(DEFAULT_FLOW_OPTION, "")
    if value == "":
        return ""
    if isinstance(value, str) and value in known_flows:
        return value
    report(context, f"the option {DEFAULT_FLOW_OPTION} is no name of a known flow, so it is ignored")
    return ""


# CORE - WRITE CONNECTOR ---------------------------------------------------------------- #


def write_flow_settings(context) -> None:
    """Write the settings file with the checked default flow, while at least one flow is routed."""
    flows = main_flows(context.contributions.content.get(CONTENT_TYPE, ()))
    if not flows:
        return
    form = settings_module()
    default_flow = checked_default_flow(context, {entry.name for entry in flows})
    context.writer.write(form.settings_path(context.module), form.render_flow_settings(default_flow))
