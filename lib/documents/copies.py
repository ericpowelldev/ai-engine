"""The written copies of an item's background documents: where each goes in the wired folder, and the pointers of a text to a document, rewritten to its copy. The documents that the items of one module share have one copy, whichever items point to them.

An item is given as the entry that the baseline gathers: its name, its module's key, its fields, and its folder. A skill inside an item brings its own documents.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional

from lib.documents.item import DOCUMENTS_FIELD, MARKDOWN_SUFFIX, SHARED_FIELD, SHARED_FOLDER, SKILLS_FIELD, part_name, shared_folder_of
from lib.documents.markers import map_texts
from lib.documents.pointers import rewrite_pointers

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class DocumentCopy:
    """One background document: the absolute path of its source, the path of its copy in the wired folder, its text, and how many characters the amendments added to it."""

    source: str
    path: str
    text: str
    added_chars: int = 0


# CONSTANTS ---------------------------------------------------------------- #

# The numbers of added characters where none are given.
no_added_chars: Mapping[str, int] = MappingProxyType({})


# HELPERS ---------------------------------------------------------------- #


def _copies_in(fields: Mapping[str, Any], source: str, target: str, text_name: str, added_chars: Mapping[str, int]) -> List[DocumentCopy]:
    """Give the copies of the documents in an item's fields, then those of its skills, from the item's folder, the folder of its copies, the name that the names of its texts start with, and the numbers of added characters by text name."""
    copies = [
        DocumentCopy(os.path.join(source, name + MARKDOWN_SUFFIX), f"{target}/{name}{MARKDOWN_SUFFIX}", text, added_chars.get(part_name(text_name, name), 0))
        for name, text in fields[DOCUMENTS_FIELD].items()
    ]
    for name, skill in fields.get(SKILLS_FIELD, {}).items():
        copies.extend(_copies_in(skill, os.path.join(source, SKILLS_FIELD, name), f"{target}/{SKILLS_FIELD}/{name}", part_name(text_name, name), added_chars))
    return copies


def _is_in(path: Optional[str], folder: str) -> bool:
    """Tell whether a path is a folder or sits in it."""
    return path is not None and (path == folder or path.startswith(folder + os.sep))


def _spellings(path: str) -> List[str]:
    """List the ways that a text can write a path: as the system does, and with forward slashes where that differs."""
    return list(dict.fromkeys((path, path.replace(os.sep, "/"))))


def _pointers_from(folder: str, copies: Iterable[DocumentCopy], wired_folder: str) -> Dict[str, str]:
    """Map each document in a folder, by its path from there, to the absolute path of its copy."""
    return {copy.source[len(folder) + 1 :].replace(os.sep, "/"): os.path.join(wired_folder, copy.path) for copy in copies if _is_in(copy.source, folder)}


def _texts_of(entry: Any) -> List[str]:
    """List the texts of an entry's fields, without the documents that it shares."""
    found: List[str] = []
    map_texts({key: value for key, value in entry.fields.items() if key != SHARED_FIELD}, found.append)
    return found


def _texts_of_session(texts: Any) -> List[str]:
    """List the texts of a session, without the shared documents."""
    of_skills = [text for skill in texts.skills.values() for text in (skill.description, skill.body)]
    return [texts.always_on, *of_skills, *(text for entries in texts.content.values() for entry in entries for text in _texts_of(entry))]


def _copies_in_use(copies: Iterable[DocumentCopy], texts: Iterable[str], wired_folder: str) -> List[DocumentCopy]:
    """Give, once each, the copies that a text points to, and those that one of these copies points to."""
    unused = {copy.path: copy for copy in copies}
    used: List[DocumentCopy] = []
    waiting = list(texts)
    while waiting and unused:
        text = waiting.pop()
        found = [unused.pop(path) for path in list(unused) if os.path.join(wired_folder, path) in text]
        used.extend(found)
        waiting.extend(copy.text for copy in found)
    return used


# CORE - DOCUMENT COPIES ---------------------------------------------------------------- #


def copies_of(entry: Any, content_type: str, places: Any, added_chars: Mapping[str, int] = no_added_chars) -> List[DocumentCopy]:
    """Give the copy of each background document of an entry, at `<content-type>/<item>/<document>.md` in its module's folder of copies, which the places give, with its number of added characters by text name."""
    return _copies_in(entry.fields, entry.folder, f"{places.wired_documents_folder(entry.module)}/{content_type}/{entry.name}", entry.name, added_chars)


def shared_copies_of(entry: Any, content_type: str, places: Any, added_chars: Mapping[str, int] = no_added_chars) -> List[DocumentCopy]:
    """Give the copy of each document that an entry's module shares among its items, at `<content-type>/~shared/<document>.md` in the module's folder of copies, with its number of added characters by text name."""
    documents = {DOCUMENTS_FIELD: entry.fields.get(SHARED_FIELD, {})}
    return _copies_in(documents, shared_folder_of(entry.folder), f"{places.wired_documents_folder(entry.module)}/{content_type}/{SHARED_FOLDER}", SHARED_FOLDER, added_chars)


def point_to_copies(text: str, folder: Optional[str], context: Any, content_type: str) -> str:
    """Rewrite each pointer of a text to a background document of the entries to the path of the document's copy: the source's path in any text, and the document's name in a text of its item, whose folder is given. In a skill inside an item, a document of the skill comes before one of the item. A shared document is reached by its source's path, and by its name in another one of its folder."""
    pointers: Dict[str, str] = {}
    wired_folder = context.wired_folder
    for entry in context.content.get(content_type, ()):
        copies, shared = copies_of(entry, content_type, context.places), shared_copies_of(entry, content_type, context.places)
        for copy in (*copies, *shared):
            for source in _spellings(copy.source):
                text = text.replace(source, os.path.join(wired_folder, copy.path))
        if _is_in(folder, entry.folder):
            pointers = {**_pointers_from(entry.folder, copies, wired_folder), **_pointers_from(folder, copies, wired_folder)}
        elif shared and folder == shared_folder_of(entry.folder):
            pointers = _pointers_from(folder, shared, wired_folder)
    return rewrite_pointers(text, pointers)


def write_copies(context: Any, content_type: str, load_of: Callable[[Any, DocumentCopy], Any]) -> None:
    """Write the copy of each background document of a content-type's items, from their texts after the content steps, and of each shared document in use, each once. `load_of` gives the measured load of a copy, from an entry whose module brings it."""
    entries = context.texts.content.get(content_type, ())
    added_chars = context.texts.added_chars
    owned = [(entry, copy) for entry in entries for copy in copies_of(entry, content_type, context.places, added_chars)]
    shared = {copy.path: (entry, copy) for entry in entries for copy in shared_copies_of(entry, content_type, context.places, added_chars)}
    texts = _texts_of_session(context.texts) if shared else ()
    used = _copies_in_use([copy for _, copy in shared.values()], texts, str(context.writer.wired_folder))
    for entry, copy in (*owned, *(shared[copy.path] for copy in used)):
        context.writer.write(copy.path, copy.text.rstrip("\n") + "\n", load_of(entry, copy))
