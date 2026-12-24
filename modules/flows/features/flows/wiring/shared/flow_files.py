"""The files that the flows add to the wired folder, their background documents and the settings of the flow scripts, and the content step that points a text to the documents."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Collection

from baseline.features.content.entry import Entry
from baseline.features.wired_folder.writer import PART_BODY, Load
from lib.documents.copies import DocumentCopy, point_to_copies, write_copies
from lib.options.settings_file import OptionCheck, read_options
from lib.sessions.flow import DEFAULT_FLOW_OPTION, FLOWS_CONTENT_TYPE

from ...flow_settings import SETTINGS_FILE_NAME, render_flow_settings
from ...validate import END_DOCUMENT, START_DOCUMENT
from .flow_skills import END_KIND, START_KIND, document_source, flows_in_name_order

# HELPERS ---------------------------------------------------------------- #


def document_kind(entry: Entry, copy: DocumentCopy) -> str:
    """Give the kind of a background document of a flow: of its own start or end document, else none."""
    for document, kind in ((START_DOCUMENT, START_KIND), (END_DOCUMENT, END_KIND)):
        if copy.source == document_source(entry, document):
            return kind
    return ""


def document_load(entry: Entry, copy: DocumentCopy) -> Load:
    """Give the load of a background document of the flows, a body counted to the module of its flow."""
    return Load(FLOWS_CONTENT_TYPE, PART_BODY, entry.module, text=copy.text.strip(), kind=document_kind(entry, copy), added_chars=copy.added_chars)


def checked_default_flow(context, known_flows: Collection[str]) -> str:
    """Give the option `default_flow`, or its default after reporting that it names no known flow. An empty text means no flow."""
    checks = {DEFAULT_FLOW_OPTION: OptionCheck(lambda value: value == "" or (isinstance(value, str) and value in known_flows), "the name of a known flow")}
    return read_options(context, checks)[DEFAULT_FLOW_OPTION]


# CORE - CONTENT STEP ---------------------------------------------------------------- #


def point_to_flow_documents(text: str, facts, _issues) -> str:
    """Write each pointer to a background document of a flow as the path of its copy."""
    return point_to_copies(text, facts.folder, facts.context, FLOWS_CONTENT_TYPE)


# CORE - WRITE CONNECTORS ---------------------------------------------------------------- #


def write_flow_documents(context) -> None:
    """Write the copy of each background document of the flows, after the content steps."""
    write_copies(context, FLOWS_CONTENT_TYPE, document_load)


def write_flow_settings(context) -> None:
    """Write the settings file with the checked default flow, while at least one flow is routed."""
    flows = [entry.name for entry in flows_in_name_order(context.content)]
    if flows:
        context.writer.write(context.places.wired_module_file(context.module_key, SETTINGS_FILE_NAME), render_flow_settings(checked_default_flow(context, flows)))
