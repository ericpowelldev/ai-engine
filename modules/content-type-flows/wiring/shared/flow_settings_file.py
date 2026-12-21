"""The settings file of the flow scripts, for the wiring of any brand: the option `default_flow` checked against the routed flows, and the file written into this module's folder of the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Set

from lib.files.python_file import load_python_file
from lib.options.settings_file import OptionCheck, check_options
from lib.sessions.flow import DEFAULT_FLOW_OPTION

from .flow_selection import CONTENT_TYPE, flows_in_name_order

flow_settings = load_python_file(Path(__file__).resolve().parents[2] / "utils" / "flows" / "flow_settings.py", once=True)

# HELPERS ---------------------------------------------------------------- #


def report(context, message: str) -> None:
    """Report one wiring issue of this module."""
    context.issues.add(context.issues.module_source(context.module_key), message)


def checked_default_flow(context, known_flows: Set[str]) -> str:
    """Give the option `default_flow`, or its default after reporting that it is no name of a known flow. An empty text names no flow, and is a name of a known flow."""
    checks = {DEFAULT_FLOW_OPTION: OptionCheck(lambda value: value == "" or (isinstance(value, str) and value in known_flows), "the name of a known flow")}
    checked = check_options(context.options, checks, context.option_defaults)
    for problem in checked.problems:
        report(context, problem)
    return checked.values[DEFAULT_FLOW_OPTION]


# CORE - WRITE CONNECTOR ---------------------------------------------------------------- #


def write_flow_settings(context) -> None:
    """Write the settings file with the checked default flow, while at least one flow is routed."""
    flows = flows_in_name_order(context.contributions.content.get(CONTENT_TYPE, ()))
    if not flows:
        return
    default_flow = checked_default_flow(context, {entry.name for entry in flows})
    context.writer.write(flow_settings.settings_path(context.module_key), flow_settings.render_flow_settings(default_flow))
