"""The evidence of an audit that comes from documents and from the places of files: the documents of one folder as one set, each section of a document with the code that it names, and an outline of each file with what uses it and what resembles it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from lib.documents.headings import headings

from .code_units import CodeFile, CodeIndex, CodeUnit
from ..rules.document_text import BACKTICKED
from .excerpts import excerpt, file_excerpt, outline
from ..rules.foreign_scripts import SCRIPT_PLACEHOLDER
from .pieces import Place

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Document:
    """A markdown document: its path, the path that a reader sees, and its text."""

    path: Path
    label: str
    text: str

    @property
    def place(self) -> Place:
        """The whole document as a reader sees it."""
        return Place(self.label, 1, len(self.text.splitlines()), self.text)


# CONSTANTS ---------------------------------------------------------------- #

PYTHON_PATH = re.compile(r"[\w./-]*\w\.py\b(?! [\w<\[-])")
# A call of a script with its words, in which the path of the program says nothing about the program itself.
COMMAND = re.compile(r"\w\.py ((?:[\w./<>\[\]-]+ ?)+)")
DOCUMENT_PATH = re.compile(r"[\w./-]*\w\.md\b")
# A name that only code has: with an underscore, in capitals, of several words in one, or followed by brackets.
CODE_NAME = re.compile(r"^(?:[\w.]+\.)?(\w*_\w+|[A-Z]{2,}|[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]*)+|\w+(?=\(\)$))(?:\(\))?$")
# More definitions of one name than this say that the document means the name and no one part of the code.
MOST_DEFINITIONS = 3
# The folder whose documents, with those beside it, tell of the whole.
MAIN_DOCUMENTS_FOLDER = "docs"

# How alike the names and the descriptions of two functions are to be shown as a possible repeat, from 0 to 1, and the most that are shown for one.
LEAST_LIKENESS = 0.75
MOST_ALIKE = 1
WORD = re.compile(r"[a-z]+")
FEWEST_WORDS = 3
COMMON_WORDS = frozenset("a all an and any are as at be by each else for from give gives has have if in into is it its list lists no none not of on one or tell than that the their them these they this those to what when where whether which who with without".split())
# The most users of one folder that an outline names, and the most characters of a description in it.
MOST_USERS_NAMED = 3
MOST_OUTLINE_CHARS = 70

# HELPERS ---------------------------------------------------------------- #


def is_web_address_part(stated: str) -> bool:
    """Tell whether a path found in a text is a part of a web address, which Windows would look for on the network."""
    return stated.startswith("//")


# CORE - DOCUMENTS ---------------------------------------------------------------- #


def document_groups(documents: Sequence[Document], limit: int) -> List[Tuple[Place, ...]]:
    """Give every document as one group, or, when they hold more than `limit` characters, those at the top and in the main folder as one group and the others as a second, which also holds the digest of each document of the first."""
    main = [document for document in documents if Path(document.label).parts[0] in (MAIN_DOCUMENTS_FOLDER, document.label)]
    others = [document for document in documents if document not in main]
    if sum(len(document.text) for document in documents) <= limit or not main or not others:
        return [tuple(document.place for document in documents)] if documents else []
    return [tuple(document.place for document in main), (*(document.place for document in others), *map(document_digest, main))]


def document_digest(document: Document) -> Place:
    """Give a document as its headings, each with the first sentence under it."""
    lines = []
    for section in sections_of(document):
        heading, _break, rest = section.text.strip().partition("\n") if section.text.lstrip().startswith("#") else ("", "", section.text)
        lines.append(f"{heading} | {_first_sentence(rest)}")
    return Place(document.label, 1, len(document.text.splitlines()), "\n".join(lines), document.text)


def _first_sentence(text: str) -> str:
    """Give the first sentence of a text."""
    return text.strip().partition("\n")[0].partition(". ")[0]


def sections_of(document: Document) -> List[Place]:
    """Split a document into its sections: what stands before the first heading, then each heading with the text under it up to the next heading."""
    lines = document.text.splitlines(keepends=True)
    starts = sorted({0, *(heading.index for heading in headings([line.rstrip("\n") for line in lines]))})
    ends = [*starts[1:], len(lines)]
    return [Place(document.label, first + 1, last, "".join(lines[first:last])) for first, last in zip(starts, ends) if "".join(lines[first:last]).strip()]


# CORE - CLAIMS ---------------------------------------------------------------- #


class NamedCode:
    """The search for the part of the code that a document names: a file by its path or by the name of its script, and a function, a class, or a constant by its name."""

    def __init__(self, index: CodeIndex, folders: Sequence[Path], scripts: Mapping[str, Sequence[Path]], whole_chars: int) -> None:
        self.index = index
        self.folders = [Path(folder) for folder in folders]
        self.scripts = {name: [Path(path).resolve() for path in paths] for name, paths in scripts.items()}
        self.definitions: Dict[str, List[Tuple[CodeFile, Place]]] = {}
        for file in index.files.values():
            if not file.is_test:
                for name, place in _definitions_in(file, whole_chars):
                    self.definitions.setdefault(name, []).append((file, place))

    def file_named(self, stated: str, document: Document) -> Optional[CodeFile]:
        """Give the file of the index that a path stands for: from the document's folder, from one of the folders, or as the end of only one path."""
        if is_web_address_part(stated):
            return None
        for folder in (document.path.parent, *self.folders):
            found = self.index.files.get((folder / stated).resolve())
            if found is not None:
                return found
        parts = Path(stated).parts
        ending = [file for path, file in self.index.files.items() if path.parts[-len(parts) :] == parts and not file.is_test]
        return ending[0] if len(ending) == 1 else None

    def places_named(self, text: str, document: Document) -> List[Place]:
        """List what a section names: each file by its description, then each function, class, and constant. A name with many definitions stands for those of the files named before it."""
        quoted = BACKTICKED.findall(text)
        files = [self.file_named(stated, document) for stated in PYTHON_PATH.findall(text)]
        names = {*SCRIPT_PLACEHOLDER.findall(text), *quoted, *(word for command in COMMAND.findall(text) for word in command.split())}
        files.extend(self.index.files.get(path) for name in sorted(names) for path in self.scripts.get(name, ()))
        found = {file_excerpt(file): None for file in files if file is not None}
        for match in filter(None, map(CODE_NAME.match, quoted)):
            definitions = self.definitions.get(match.group(1), [])
            near = [definition for definition in definitions if definition[0] in files]
            for file, place in near or (definitions if len(definitions) <= MOST_DEFINITIONS else []):
                files.append(file)
                found[place] = None
        return list(found)


def _definitions_in(file: CodeFile, whole_chars: int) -> List[Tuple[str, Place]]:
    """List each function, class, and constant that a file defines, as a place."""
    found = [(unit.short_name, excerpt(unit, whole_chars=whole_chars)) for unit in file.functions]
    found.extend((node.name, outline(file, node)) for node in ast.walk(file.tree) if isinstance(node, ast.ClassDef))
    found.extend((name, Place(file.label, min(lines), max(lines), file.text_of_lines(lines))) for name, lines in file.assigned.items())
    return found


def claim_groups(documents: Sequence[Document], code: NamedCode) -> List[Tuple[Place, ...]]:
    """Give each section of a document that names a part of the code, with each part that it names."""
    sections = [(section, code.places_named(section.text, document)) for document in documents for section in sections_of(document)]
    return [(section, *parts) for section, parts in sections if parts]


# CORE - PLACEMENT ---------------------------------------------------------------- #


def words_of(unit: CodeUnit) -> Counter:
    """Count the words of a function's name and of the first line of its docstring, without the common ones and the names of its class."""
    text = f"{unit.short_name.replace('_', ' ')} {_first_line(unit.node)}"
    return Counter(_words(text))


def _words(text: str) -> List[str]:
    """List the words of a text in small letters and without the end of a plural, leaving out the common ones."""
    return [word[:-1] if word.endswith("s") else word for word in WORD.findall(text.lower()) if word not in COMMON_WORDS]


def _first_line(node: ast.AST) -> str:
    """Give the first line of the docstring of a function or a file, or an empty text."""
    return (ast.get_docstring(node) or "").partition("\n")[0]


class Likeness:
    """The functions of an index by the words that name and describe them, to find for each those of other files that seem to do the same job."""

    def __init__(self, units: Iterable[CodeUnit]) -> None:
        self.words = {unit: words_of(unit) for unit in units}
        self.holders: Dict[str, List[CodeUnit]] = {}
        for unit, words in self.words.items():
            for word in words:
                self.holders.setdefault(word, []).append(unit)
        count = max(len(self.words), 1)
        self.weights = {word: math.log(1 + count / len(units)) for word, units in self.holders.items()}
        self.sizes = {unit: math.sqrt(sum((self.weights[word] * number) ** 2 for word, number in words.items())) for unit, words in self.words.items()}

    def like(self, unit: CodeUnit) -> List[CodeUnit]:
        """List the functions of other files most like a function, the most alike first. A function described in few words is like none."""
        words = self.words[unit]
        if len(words) < FEWEST_WORDS:
            return []
        products: Counter = Counter()
        for word, number in words.items():
            for other in self.holders[word]:
                if other.file is not unit.file:
                    products[other] += self.weights[word] ** 2 * number * self.words[other][word]
        alike = [(product / (self.sizes[unit] * self.sizes[other]), other) for other, product in products.items()]
        return [other for share, other in sorted(alike, key=lambda pair: (-pair[0], pair[1].file.label, pair[1].first_line)) if share >= LEAST_LIKENESS][:MOST_ALIKE]


def users_line(users: Sequence[str]) -> str:
    """Say what uses a file, by the folders of its users, naming the users of a folder where they are few."""
    folders: Dict[str, List[str]] = {}
    for user in users:
        folder, _slash, name = user.rpartition("/")
        folders.setdefault(folder, []).append(name)
    said = [f"{folder or '.'}/ ({', '.join(names) if len(names) <= MOST_USERS_NAMED else f'{len(names)} files'})" for folder, names in folders.items()]
    return f"Used by: {', '.join(said) or 'nothing that names it'}"


def _cut(text: str) -> str:
    """Cut a description after the most words that an outline shows."""
    return text if len(text) <= MOST_OUTLINE_CHARS else f"{text[:MOST_OUTLINE_CHARS].rpartition(' ')[0]} ..."


def code_outline(file: CodeFile, users: Sequence[str], likeness: Likeness) -> Place:
    """Give the outline of a file of code: its description, what uses it, and a line for each function, with the function of another file that seems to do the same job."""
    lines = [f"Description: {file.docstring or 'none'}", users_line(users), "Functions:"]
    described = []
    for unit in file.functions:
        said = _first_line(unit.node)
        described.append(said)
        resembled = "".join(f" [resembles {other.name} of {other.file.label}]" for other in (likeness.like(unit) if unit in likeness.words else ()))
        lines.append(f"- {unit.name}: {_cut(said)}{resembled}")
    return Place(file.label, 1, len(file.lines), "\n".join(lines), "\n".join(described))


def document_outline(document: Document, users: Sequence[str]) -> Place:
    """Give the outline of a document: its headings, its first paragraph, and what points to it."""
    lines = document.text.splitlines()
    titles = [f"- {title.title}" for title in headings(lines)]
    opening = next((line for line in lines if len(line.split()) > FEWEST_WORDS and not line.startswith("#")), "")
    return Place(document.label, 1, len(lines), "\n".join([f"Opening: {_first_sentence(opening)}", users_line(users), "Headings:", *titles]))


def code_users(index: CodeIndex) -> Dict[Path, List[str]]:
    """Give, for each file of an index, the files outside the tests that import it, by their labels."""
    found: Dict[Path, Set[str]] = {}
    for path, reached in index.imported.items():
        if not index.files[path].is_test:
            for other in reached:
                found.setdefault(other, set()).add(index.files[path].label)
    return {path: sorted(labels) for path, labels in found.items()}


def document_users(documents: Sequence[Document], texts: Sequence[Document], folders: Sequence[Path]) -> Dict[str, List[str]]:
    """Give, for each document by its label, the documents and the files of code whose text names it by a path."""
    by_path = {document.path.resolve(): document.label for document in documents}
    found: Dict[str, Set[str]] = {}
    for text in texts:
        for stated in set(DOCUMENT_PATH.findall(text.text)):
            if is_web_address_part(stated):
                continue
            for folder in (text.path.parent, *folders):
                label = by_path.get((folder / stated).resolve())
                if label is not None and label != text.label:
                    found.setdefault(label, set()).add(text.label)
                    break
    return {label: sorted(users) for label, users in found.items()}
