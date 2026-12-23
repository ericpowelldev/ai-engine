"""The audit `readme_levels`: each place where a `README.md` names a file or a folder that sits deeper than directly beneath it, by its path from there or by a name that only one place below has. A pointer to another document may lead anywhere."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
from pathlib import Path, PurePosixPath
from typing import List, Sequence, Set

from baseline.file_names import MODULE_FILE_NAME
from lib.documents.fences import fenced_line_indexes
from lib.documents.item import MARKDOWN_SUFFIX, README_FILE
from lib.files.files import read_json_object_or_problem

from ..declared import CONTENT_TYPES_FIELD
from .findings import Finding, excerpt
from .files import FIXTURES_FOLDER, SKIPPED_FOLDERS, TESTS_FOLDER, TEXT_SUFFIXES, read_lines, relative_name
from .neutral_parts import SETTINGS_PLACE

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "readme_levels"

# A path: names joined by slashes, where a name can be a placeholder such as `<brand>`. What follows a scheme, a variable, or a placeholder is a path from somewhere else.
PATH_TOKEN = re.compile(r"(?<![\w./:~<>${}-])(?:\./)?(?:[\w.~-]|<[\w -]+>)+(?:/(?:[\w.~-]|<[\w -]+>)+)*/?")
PLACEHOLDER = re.compile(r"<[^<>]+>")
# The words after which a name stands for one of a kind, as in "a folder with a `profile.json`".
ONE_OF_A_KIND = re.compile(r"\b(?:an?|any|each|every)\s+`?$", re.IGNORECASE)
# A line of a drawn tree whose entry is not in the first column of the tree.
TREE_ENTRY = re.compile(r"^[ \t|\u2502].*?[\u251c\u2514+`][\u2500-]+ *(\S+)")


LEVELS_ALLOWED = 1
MESSAGE = "names what sits deeper than directly beneath it, {places}, in the line \"{line}\""

# HELPERS ---------------------------------------------------------------- #


def places_below(folder: Path) -> List[str]:
    """List the path of each file and folder below a folder, a folder's with a slash at its end, leaving out hidden folders and caches."""
    found: List[str] = []
    for current, folders, names in os.walk(folder):
        folders[:] = sorted(name for name in folders if name not in SKIPPED_FOLDERS and not name.startswith("."))
        start = relative_name(folder, Path(current))
        prefix = "" if start == "." else f"{start}/"
        found.extend((*(f"{prefix}{name}/" for name in folders), *(prefix + name for name in sorted(names))))
    return found


def levels_of(place: str) -> int:
    """Count the levels of a path, a slash at its end ignored."""
    return len(place.rstrip("/").split("/"))


def is_file_name(text: str) -> bool:
    """Tell whether the last name of a path is that of a file, by its suffix."""
    return not text.endswith("/") and text.endswith(TEXT_SUFFIXES) and not text.rsplit("/", 1)[-1].startswith(".")


def handled_content(folder: Path) -> Set[str]:
    """Give the folder of each content-type that the module of a folder handles, a place in every module and not the one below this folder."""
    declared, _problem = read_json_object_or_problem(folder / MODULE_FILE_NAME)
    content_types = (declared or {}).get(CONTENT_TYPES_FIELD)
    return {f"{SETTINGS_PLACE[0]}/{name}" for name in content_types} if isinstance(content_types, dict) else set()


def named_texts(line: str, is_fenced: bool) -> List[str]:
    """List each text of a line that can be a path, or the entry of a drawn tree. A name for one of a kind is no path, and what ends a sentence is no part of one."""
    entry = TREE_ENTRY.match(line) if is_fenced else None
    if entry:
        return [entry.group(1)]
    return [match.group(0).rstrip(".") for match in PATH_TOKEN.finditer(line) if not ONE_OF_A_KIND.search(line[: match.start()])]


# CORE - README LEVELS ---------------------------------------------------------------- #


def matching_places(text: str, places: Sequence[str]) -> List[str]:
    """List the places below a document that a text names: the one with that path from there, or each one whose path ends with it. The tests and the fixtures repeat the names of what they mirror, so they count only by their whole path."""
    pattern = "[^/]+".join(map(re.escape, PLACEHOLDER.split(text.rstrip("/")))) + ("/" if text.endswith("/") else "/?")
    direct = [place for place in places if re.fullmatch(pattern, place)]
    return direct or [place for place in places if re.search(rf"/{pattern}$", place) and not {FIXTURES_FOLDER, TESTS_FOLDER} & set(place.split("/"))]


def deep_place(text: str, places: Sequence[str]) -> str:
    """Give the place below a document that a text names and that sits too deep, or an empty text. A placeholder counts only for a file, since a folder with one is a pattern, and a text that ends the paths of several places names a kind of thing."""
    text = text[2:] if text.startswith("./") else text
    if text.endswith(MARKDOWN_SUFFIX) or not ("/" in text or is_file_name(text)) or (PLACEHOLDER.search(text) and not is_file_name(text)):
        return ""
    found = matching_places(text, places)
    is_one = len({PurePosixPath(place).parent for place in found}) == 1 if PLACEHOLDER.search(text) else len(found) == 1
    return found[0] if is_one and levels_of(found[0]) > LEVELS_ALLOWED else ""


def judged_readmes(files: Sequence[Path]) -> List[Path]:
    """List the `README.md` files among some documents, without those of the items of a module's content, which are texts of the item."""
    readmes = [path for path in map(Path, files) if path.name == README_FILE]
    return [path for path in readmes if not any(part.name == SETTINGS_PLACE[0] and (part.parent / MODULE_FILE_NAME).is_file() for part in path.parents)]


def readme_level_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each line of a `README.md` among the documents that names what sits deeper than directly beneath it, with each document's path relative to the folder."""
    findings: List[Finding] = []
    for readme in judged_readmes(files):
        lines, places, handled = read_lines(readme), places_below(readme.parent), handled_content(readme.parent)
        fenced = fenced_line_indexes(lines)
        for index, line in enumerate(lines):
            texts = [(text, deep_place(text, places)) for text in named_texts(line, index in fenced) if text.rstrip("/") not in handled]
            deep = list(dict.fromkeys(place for _text, place in texts if place))
            if deep:
                first = next(text for text, place in texts if place)
                message = MESSAGE.format(places=" and ".join(deep), line=excerpt(line.strip(), line.strip().index(first)))
                findings.append(Finding(AUDIT_NAME, relative_name(folder, readme), index + 1, message))
    return findings
