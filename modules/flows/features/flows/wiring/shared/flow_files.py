"""The files that the flows add to the wired folder, their background documents and the settings of the flow scripts, and the content step that points a text to the documents."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Collection, Optional

from baseline.features.content.entry import Entry
from baseline.features.wired_folder.writer import PART_BODY, Load
from lib.documents.copies import DocumentCopy, point_to_copies, write_copies
from lib.options.settings_file import OptionCheck, read_options
from lib.sessions.flow import DEFAULT_FLOW_OPTION, FLOWS_CONTENT_TYPE

from ...flow_settings import render_flow_settings, settings_path
from ...validate import END_DOCUMENT, START_DOCUMENT
from .flow_skills import document_source, flow_skill_name, flows_in_name_order

# HELPERS ---------------------------------------------------------------- #


def document_load(entry: Entry, copy: DocumentCopy) -> Optional[Load]:
    """Give the load of the start or the end document of a flow, which the agent reads with the flow, or None for a document that loads only when the agent reads it."""
    for document in (START_DOCUMENT, END_DOCUMENT):
        if copy.source == document_source(entry, document):
            return Load(FLOWS_CONTENT_TYPE, PART_BODY, entry.module, name=f"{flow_skill_name(entry.name)}/{document}.md")
    return None


def checked_default_flow(context, known_flows: Collection[str]) -> str:
    """Give the option `default_flow`, or its default after reporting that it names no known flow. An empty text means no flow."""
    checks = {DEFAULT_FLOW_OPTION: OptionCheck(lambda value: value == "" or (isinstance(value, str) and value in known_flows), "the name of a known flow")}
    return read_options(context, checks)[DEFAULT_FLOW_OPTION]


# CORE - CONTENT STEP ---------------------------------------------------------------- #


def point_to_flow_documents(text: str, facts, _issues) -> str:
    """Write each pointer to a background document of a flow as the path of its copy."""
    return point_to_copies(text, facts.folder, facts.context.content.get(FLOWS_CONTENT_TYPE, ()), FLOWS_CONTENT_TYPE, facts.context.wired_folder)


# CORE - WRITE CONNECTORS ---------------------------------------------------------------- #


def write_flow_documents(context) -> None:
    """Write the copy of each background document of the flows, after the content steps."""
    write_copies(context, FLOWS_CONTENT_TYPE, document_load)


def write_flow_settings(context) -> None:
    """Write the settings file with the checked default flow, while at least one flow is routed."""
    flows = [entry.name for entry in flows_in_name_order(context.content)]
    if flows:
        context.writer.write(settings_path(context.module_key), render_flow_settings(checked_default_flow(context, flows)))
