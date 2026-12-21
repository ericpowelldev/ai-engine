"""The documents of a flow: their names, which the content steps know each document's text by as `<flow>--<document>`, the paths in the wired folder of those written (`start.md`, `end.md`, and the background documents), the map from each written document's file name to its path, and the write connector that writes them after the content steps."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from baseline.content.entry import Entry
from baseline.content.steps import DOCUMENTS_FIELD
from baseline.wired_folder.writer import PART_BODY, Load
from lib.documents.pointers import rewrite_pointers

from .flow_selection import CONTENT_TYPE, flow_procedure_name, flows_in_name_order

# CONSTANTS ---------------------------------------------------------------- #

DOCUMENTS_FOLDER = "documents"
DOCUMENT_SUFFIX = ".md"
# The names of a flow's documents: each file's name without `.md`, the second half of the name `<flow>--<document>` that the content steps know its text by.
README_DOCUMENT = "README"
START_DOCUMENT = "start"
END_DOCUMENT = "end"
START_FILE = START_DOCUMENT + DOCUMENT_SUFFIX
END_FILE = END_DOCUMENT + DOCUMENT_SUFFIX
# The documents that the agent reads as a flow starts and ends, so each is measured as a load, and each is written only when it holds text.
LOADED_DOCUMENTS = (START_FILE, END_FILE)
DOCUMENT_LOAD_NAME = "{procedure}/{file}"

# HELPERS ---------------------------------------------------------------- #


def document_path(entry: Entry, file: str) -> str:
    """Give the path of a flow's document in the wired folder: `documents/<module>/flows/<flow>/<file>`."""
    return f"{DOCUMENTS_FOLDER}/{entry.module}/{CONTENT_TYPE}/{entry.name}/{file}"


def documents_of(entry: Entry) -> Dict[str, str]:
    """Give the documents of a flow that are written, by file name: `start.md` and `end.md` when they hold text, and every background document."""
    found = {}
    for document, text in entry.fields[DOCUMENTS_FIELD].items():
        file = document + DOCUMENT_SUFFIX
        if file not in LOADED_DOCUMENTS or text.strip():
            found[file] = text
    return found


def pointers_of(entry: Entry, wired_folder: Path) -> Dict[str, str]:
    """Map the file's name of each written document of a flow to the absolute path of its copy."""
    return {file: str(Path(wired_folder) / document_path(entry, file)) for file in documents_of(entry)}


def document_load(entry: Entry, file: str) -> Optional[Load]:
    """Give the load of a document that the agent reads as the flow starts or ends, measured over the whole written text, or None for a background document, which loads only when the agent reads it."""
    if file not in LOADED_DOCUMENTS:
        return None
    return Load(CONTENT_TYPE, PART_BODY, entry.module, name=DOCUMENT_LOAD_NAME.format(procedure=flow_procedure_name(entry), file=file))


def documents_to_write(entries: List[Entry], wired_folder: Path) -> List[tuple]:
    """Give each document of the routed flows as its path, its text with its pointers rewritten, and its load or None."""
    written = []
    for entry in flows_in_name_order(entries):
        pointers = pointers_of(entry, wired_folder)
        for file, text in documents_of(entry).items():
            written.append((document_path(entry, file), rewrite_pointers(text, pointers), document_load(entry, file)))
    return written


# CORE - WRITE CONNECTOR ---------------------------------------------------------------- #


def write_flow_documents(context) -> None:
    """Write each document of the routed flows, after the content steps, at `documents/<module>/flows/<flow>/<file>` of the wired folder."""
    entries = list(context.contributions.content.get(CONTENT_TYPE, ()))
    for path, text, load in documents_to_write(entries, context.writer.wired_folder):
        context.writer.write(path, text.rstrip("\n") + "\n", load)
