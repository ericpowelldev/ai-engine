"""The reader of an item of content that is a folder: a `README.md` with a frontmatter, its background documents (the other markdown files directly beside it), and the files of its `scripts/`. Beside the items, a folder `~shared` may hold documents that several of them share. What a content-type adds to this form is for its own validator to read."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Collection, Dict, Iterator, List, Optional, Tuple

from lib.documents.documents import read_document
from lib.forms.handed import is_text
from lib.options.caps import soft_cap_warning

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Item:
    """One item as read: its folder, the frontmatter and the body of its `README.md`, each background document's text by its file's name without `.md`, and the path in the item of each file in `scripts/`."""

    folder: Path
    frontmatter: dict
    body: str
    documents: Dict[str, str]
    scripts: Tuple[str, ...]

    @property
    def name(self) -> str:
        """Give the item's name, the one of its folder."""
        return self.folder.name


# CONSTANTS ---------------------------------------------------------------- #

README_FILE = "README.md"
MARKDOWN_SUFFIX = ".md"
SCRIPTS_FOLDER = "scripts"
CACHE_FOLDER = "__pycache__"

# The fields of an entry whose texts have names of their own: its background documents, an object from a document's name to its text, and its skills, an object from a skill's name to the skill's own fields. The files of such a skill sit in the item's folder `skills/<name>/`.
DOCUMENTS_FIELD = "documents"
SKILLS_FIELD = "skills"

# The folder beside the items that holds the documents they share, and the field of an entry with the texts of these documents by name. No item has a name that starts with the prefix.
SHARED_PREFIX = "~"
SHARED_FOLDER = f"{SHARED_PREFIX}shared"
SHARED_FIELD = "shared_documents"

# Joins an item's name with the name of a part of it, a document or a skill, into the name of the part's text.
PART_NAME_SEPARATOR = "--"

DESCRIPTION_LIMIT = "description_chars"

# HELPERS ---------------------------------------------------------------- #


def visible_items(folder: Path) -> List[Path]:
    """List the items of a folder in name order, without the hidden ones and Python's caches."""
    return sorted((item for item in folder.iterdir() if not item.name.startswith(".") and item.name != CACHE_FOLDER), key=lambda item: item.name)


def _files_of(folder: Path) -> Iterator[Path]:
    """Give each visible file of a folder, at any depth."""
    for item in visible_items(folder):
        if item.is_dir():
            yield from _files_of(item)
        else:
            yield item


def part_name(item: str, part: str) -> str:
    """Give the name of the text of an item's document or skill, `<item>--<part>`."""
    return f"{item}{PART_NAME_SEPARATOR}{part}"


def shared_folder_of(folder: str) -> str:
    """Give the folder of the shared documents beside an item's folder, which for a shared document is its own folder."""
    return os.path.join(os.path.dirname(folder), SHARED_FOLDER)


def description_problem(frontmatter: dict) -> Optional[str]:
    """Return what is wrong with the form of the description in a frontmatter, or None."""
    if not is_text(frontmatter.get("description")):
        return "description must be a text with something in it"
    return None


def description_warning(frontmatter: dict, cap: Optional[int], cut_percent: Optional[int]) -> Optional[str]:
    """Return the warning for a description over its cap, or None, also when there is no cap or no text."""
    description = frontmatter.get("description")
    return soft_cap_warning("the description", len(description), cap, cut_percent) if is_text(description) else None


def _read_readme(folder: Path) -> Tuple[dict, str, Optional[str]]:
    """Read an item's `README.md`, giving its frontmatter, its body, and what keeps the item from being read, or None."""
    if folder.name.startswith(SHARED_PREFIX):
        return {}, "", f"{folder.name}: a name may not start with {SHARED_PREFIX}"
    if PART_NAME_SEPARATOR in folder.name:
        return {}, "", f"{folder.name}: a name may not hold {PART_NAME_SEPARATOR}"
    if not (folder / README_FILE).is_file():
        return {}, "", f"{folder.name}: is no folder with a {README_FILE}"
    frontmatter, body, problem = read_document(folder / README_FILE)
    if problem is None and frontmatter is None:
        problem = "has no frontmatter"
    return frontmatter or {}, body, f"{README_FILE}: {problem}" if problem else None


def _read_background(path: Path, name: str, place: str) -> Tuple[str, Optional[str]]:
    """Read a background document by its name in its folder, giving its text and what is wrong with it, or None. `place` says where such a document sits."""
    if "/" in name:
        return "", f"a background document sits directly {place}"
    if PART_NAME_SEPARATOR in name:
        return "", f"a document's name may not hold {PART_NAME_SEPARATOR}"
    frontmatter, text, problem = read_document(path)
    if problem is None and frontmatter is not None:
        problem = "a background document takes no frontmatter"
    return text, problem


# CORE - ITEM READER ---------------------------------------------------------------- #


def read_item(folder: Path, apart: Collection[str] = ()) -> Tuple[Optional[Item], List[str]]:
    """Read the item in a folder, giving it, or None when its `README.md` cannot be used, with the problems found. A file that is no part of the form is a problem and is left out. The folders of the item named in `apart` are left for the content-type to read."""
    folder = Path(folder)
    frontmatter, body, problem = _read_readme(folder)
    if problem:
        return None, [problem]
    documents: Dict[str, str] = {}
    scripts: List[str] = []
    problems: List[str] = []
    for path in _files_of(folder):
        relative = path.relative_to(folder)
        if relative.parts[0] in apart or relative.as_posix() == README_FILE:
            continue
        if relative.parts[0] == SCRIPTS_FOLDER and len(relative.parts) > 1:
            scripts.append(relative.as_posix())
            continue
        name = relative.with_suffix("").as_posix()
        if path.suffix != MARKDOWN_SUFFIX:
            text, problem = "", f"is neither a markdown document nor in {SCRIPTS_FOLDER}/"
        else:
            text, problem = _read_background(path, name, f"beside {README_FILE}")
        if problem:
            problems.append(f"{relative.as_posix()}: {problem}, so it is left out")
        else:
            documents[name] = text
    return Item(folder, frontmatter, body, documents, tuple(scripts)), problems


def read_shared(folder: Path) -> Tuple[Dict[str, str], List[str]]:
    """Read the shared documents in a folder `~shared`, giving each text by its file's name without `.md`, and the problems found. A file that is no markdown document directly in the folder is a problem and is left out, and a missing folder has none."""
    documents: Dict[str, str] = {}
    problems: List[str] = []
    for path in _files_of(folder) if folder.is_dir() else ():
        relative = path.relative_to(folder)
        name = relative.with_suffix("").as_posix()
        text, problem = _read_background(path, name, f"in {SHARED_FOLDER}/") if path.suffix == MARKDOWN_SUFFIX else ("", "is no markdown document")
        if problem:
            problems.append(f"{relative.as_posix()}: {problem}, so it is left out")
        else:
            documents[name] = text
    return documents, problems
