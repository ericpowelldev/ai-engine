"""The background documents of guide folders: their paths in the wired folder, the map from each document's file name to its path, and the write connector that writes each document once, after the content steps."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable

from baseline.content.entry import Entry
from lib.documents.pointers import rewrite_pointers

from .guide_selection import CONTENT_TYPE, goes_to_main_session

# CONSTANTS ---------------------------------------------------------------- #

DOCUMENTS_FOLDER = "documents"

# HELPERS ---------------------------------------------------------------- #


def document_path(module: str, folder: str, file: str) -> str:
    """Give the path of a background document in the wired folder: `documents/<module>/<folder>/<file>`."""
    return f"{DOCUMENTS_FOLDER}/{module}/{folder}/{file}"


def pointers_of(entry: Entry, wired_folder: Path) -> Dict[str, str]:
    """Map the file's name of each background document of a guide to the absolute path of its written copy."""
    folder = entry.fields.get("folder", "")
    return {document["file"]: str(Path(wired_folder) / document_path(entry.module, folder, document["file"])) for document in entry.fields.get("background", [])}




def documents_to_write(entries: Iterable[Entry], wired_folder: Path) -> Dict[str, str]:
    """Give each background document of the guides that go to the main session once, by its path, with its text, its pointers rewritten."""
    documents: Dict[str, str] = {}
    for entry in entries:
        if not goes_to_main_session(entry):
            continue
        pointers = pointers_of(entry, wired_folder)
        for document in entry.fields.get("background", []):
            path = document_path(entry.module, entry.fields.get("folder", ""), document["file"])
            documents.setdefault(path, rewrite_pointers(document["body"], pointers))
    return documents


# CORE - WRITE CONNECTOR ---------------------------------------------------------------- #


def write_background_documents(context) -> None:
    """Write each background document of the routed guides, after the content steps, at `documents/<module>/<folder>/<file>` of the wired folder. It loads only when the agent reads it, so it states no load."""
    entries = context.contributions.content.get(CONTENT_TYPE, ())
    for path, text in documents_to_write(entries, context.writer.wired_folder).items():
        context.writer.write(path, text.rstrip("\n") + "\n")
