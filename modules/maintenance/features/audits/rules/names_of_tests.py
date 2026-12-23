"""The audit `names_of_tests`: each test file whose name names nothing that its code imports, loads, or uses. A test file is named for what it tests."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import List, Sequence, Set

from .findings import Finding
from .files import TESTS_FOLDER, relative_name
from .python_code import FUNCTION_NODES, docstring_nodes, imports_of, last_name, nodes_of, parse_python

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "names_of_tests"
TEST_FILE = re.compile(r"^test_(\w+)\.py$")

# The start of a word that is long enough to be the same word in another form, such as `amend` in `amendments`, and the words that say nothing of what is tested.
STEM_CHARS = 5
COMMON_WORDS = frozenset({"and", "are", "case", "file", "files", "for", "from", "has", "in", "is", "its", "of", "on", "test", "tests", "the", "to", "with"})
WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z][a-z]+|[a-z]+|\d+")

MESSAGE = "no code of the test names {words}, for which the file is named: it imports {used}"
MOST_USED_SHOWN = 4

# HELPERS ---------------------------------------------------------------- #


def words_of(text: str) -> Set[str]:
    """Give the words of a name or a text, in lower case, each cut to the start that its other forms share."""
    words = {word.lower() for word in WORD.findall(text)}
    return {word.rstrip("s")[:STEM_CHARS] for word in words if word not in COMMON_WORDS and len(word) > 1}


def named_in(tree: ast.Module) -> Set[str]:
    """Give the words of what the code of a test imports, loads, calls, and states as a text, without the names that the test gives itself: its docstrings, its classes, and its functions."""
    imported = {part for name in imports_of(tree) for part in (*name.parts, *name.members)}
    skipped = docstring_nodes(tree)
    own = {node.name for node in nodes_of(tree) if isinstance(node, (ast.ClassDef, *FUNCTION_NODES))}
    used = {last_name(node) for node in nodes_of(tree)} - own
    texts = {node.value for node in nodes_of(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skipped}
    return {word for text in (*imported, *used, *texts) for word in words_of(text)}


def used_files(tree: ast.Module) -> List[str]:
    """List the last parts of what a test imports, those of the test itself and of the standard library's test runner left out."""
    return sorted({member for name in imports_of(tree) if name.parts and name.members for member in name.members if name.parts[0] not in ("typing", "unittest", "pathlib", "__future__")})


def mirrors_a_file(path: Path, folder: Path, name: str) -> bool:
    """Tell whether the place that a test mirrors holds a file or a folder of the name that the test has, which the test can reach through what it runs."""
    parts = path.relative_to(folder).parts[:-1]
    place = Path(folder).joinpath(*(part for part in parts if part != TESTS_FOLDER))
    return any(found.stem.replace("-", "_") == name for found in place.glob("*"))


# CORE - NAMES OF TESTS ---------------------------------------------------------------- #


def name_of_test_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each test file among the Python files whose name shares no word with its code and is no name of the place that it mirrors, with each path relative to the folder."""
    findings: List[Finding] = []
    for path in map(Path, files):
        parts = path.relative_to(folder).parts
        match = TEST_FILE.match(path.name)
        if match is None or TESTS_FOLDER not in parts:
            continue
        wanted, tree = words_of(match.group(1)), parse_python(path)
        if wanted and not wanted & named_in(tree) and not mirrors_a_file(path, folder, match.group(1)):
            used = ", ".join(used_files(tree)[:MOST_USED_SHOWN]) or "nothing of the engine"
            findings.append(Finding(AUDIT_NAME, relative_name(folder, path), 0, MESSAGE.format(words=match.group(1).replace("_", " "), used=used)))
    return findings
