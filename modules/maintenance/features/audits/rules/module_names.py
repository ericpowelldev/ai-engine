"""The audit `module_names`: each text value in code that is the label of a known module, which identifies nothing, and each one in the baseline or the library that is a content-type, which belongs to the module that handles it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Collection, Dict, List, Optional, Sequence, Tuple

from baseline.file_names import BASELINE_FOLDER_NAME, LIB_FOLDER_NAME

from .findings import Finding
from .files import TESTS_FOLDER, part_of, relative_name
from .python_code import docstring_nodes, last_name, names_used, nodes_of, parse_python

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "module_names"

# The attributes and keys that hold the label of a module, and the word in the name of a constant for one.
LABEL_NAMES = ("label", "name")
MODULE_WORD = "MODULE"

# A folder of content by its path, `content/<type>`, wherever it starts and whatever follows.
CONTENT_PATH = re.compile(r"(?:^|/)content/([a-z0-9-]+)(?:/|$)")

# The words in the names of code that say what a text stands for: a content-type, or the name of a field.
TYPE_WORD = "type"
CONTENT_WORD = "content"
FIELD_WORDS = ("attribute", "field", "frontmatter", "key", "metadata")

LABEL_MESSAGE = "types {value}, the label of a module, which identifies nothing"
CONTENT_TYPE_MESSAGE = "names the content-type {value}, which belongs to the module that handles it"

# HELPERS ---------------------------------------------------------------- #


def parents_of(tree: ast.AST) -> Dict[int, ast.AST]:
    """Give the node that holds each node of a tree, by the id of the held one."""
    return {id(child): node for node in nodes_of(tree) for child in ast.iter_child_nodes(node)}


def text_nodes(tree: ast.Module) -> List[ast.Constant]:
    """List the text values of a file in the order of its lines, without its docstrings and the fixed pieces of its f-strings."""
    left_out = docstring_nodes(tree) | {id(piece) for node in nodes_of(tree) if isinstance(node, ast.JoinedStr) for piece in node.values}
    found = [node for node in nodes_of(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in left_out]
    return sorted(found, key=lambda node: (node.lineno, node.col_offset))


def assigned_name(node: ast.AST, parents: Dict[int, ast.AST]) -> str:
    """Give the name that a statement assigns a value to directly, or an empty text."""
    holder = parents.get(id(node))
    if isinstance(holder, ast.Assign):
        return last_name(holder.targets[0])
    return last_name(holder.target) if isinstance(holder, ast.AnnAssign) else ""


def compared_with(node: ast.AST, parents: Dict[int, ast.AST]) -> Optional[ast.Compare]:
    """Give the comparison that a text is a side of, alone or in a list of values, or None."""
    holder = parents.get(id(node))
    if isinstance(holder, (ast.List, ast.Set, ast.Tuple)):
        holder = parents.get(id(holder))
    return holder if isinstance(holder, ast.Compare) else None


# CORE - LABELS ---------------------------------------------------------------- #


def is_label(node: ast.Constant, parents: Dict[int, ast.AST]) -> bool:
    """Tell whether a text that equals a module's label stands for it. A label of several words does, and one that is a plain word does only where the code speaks of a module or compares a label."""
    if re.search(r"[^a-z0-9]", node.value):
        return True
    comparison = compared_with(node, parents)
    sides = [comparison.left, *comparison.comparators] if comparison else []
    holds_label = any(last_name(side) in LABEL_NAMES and isinstance(side, ast.Attribute) for side in sides)
    return holds_label or MODULE_WORD in assigned_name(node, parents)


# CORE - CONTENT-TYPES ---------------------------------------------------------------- #


def is_one_of_a_set(name: str, value: str, names: Collection[str]) -> bool:
    """Tell whether a constant is one of several values that share the start of their names, as `STARTED_BY_SKILLS` beside `STARTED_BY_AGENT`."""
    start = name[: -len(value)] if name.lower().endswith(value.replace("-", "_")) else ""
    return bool(start) and any(other.startswith(start) for other in names if other != name)


def is_field(node: ast.Constant, parents: Dict[int, ast.AST], names: Collection[str]) -> bool:
    """Tell whether the code shows that a text is a field's name or another value, and no content-type: by the name of its constant, or by the name of the object that it is a key of."""
    name = assigned_name(node, parents).lower()
    if name:
        return TYPE_WORD not in name.split("_") and (any(word in name for word in FIELD_WORDS) or is_one_of_a_set(assigned_name(node, parents), node.value, names))
    holder = parents.get(id(node))
    if isinstance(holder, ast.Call) and isinstance(holder.func, ast.Attribute) and node in holder.args[:1]:
        read_from = holder.func.value
    elif isinstance(holder, ast.Subscript):
        read_from = holder.value
    else:
        return False
    words = " ".join(names_used(read_from)).lower()
    return CONTENT_WORD not in words and TYPE_WORD not in words and any(word in words for word in FIELD_WORDS)


def content_type_in(node: ast.Constant, parents: Dict[int, ast.AST], names: Collection[str], content_types: Collection[str]) -> str:
    """Give the content-type that a text names, as its whole value or in the path of a folder of content, or an empty text."""
    if node.value in content_types:
        return "" if is_field(node, parents, names) else node.value
    return next((found for found in CONTENT_PATH.findall(node.value) if found in content_types), "")


# CORE - MODULE NAMES ---------------------------------------------------------------- #


def file_problems(tree: ast.Module, labels: Collection[str], content_types: Collection[str]) -> List[Tuple[int, str]]:
    """List the lines of one file that type a label or name a content-type."""
    parents = parents_of(tree)
    names = {last_name(target) for node in tree.body if isinstance(node, ast.Assign) for target in node.targets}
    found: List[Tuple[int, str]] = []
    for node in text_nodes(tree):
        if node.value in labels and is_label(node, parents):
            found.append((node.lineno, LABEL_MESSAGE.format(value=node.value)))
        content_type = content_type_in(node, parents, names, content_types)
        if content_type:
            found.append((node.lineno, CONTENT_TYPE_MESSAGE.format(value=content_type)))
    return list(dict.fromkeys(found))


def module_name_findings(files: Sequence[Path], folder: Path, engine_root: Path, labels: Collection[str], content_types: Collection[str]) -> List[Finding]:
    """Report each line of the Python files that types the label of a known module, and in the baseline and the library each line that names a content-type of a module, with each path relative to the folder. The baseline's own content-type is no part of the content-types given, and a test names what it needs."""
    engine_root = Path(engine_root).resolve()
    findings: List[Finding] = []
    for path in files:
        if TESTS_FOLDER in Path(path).relative_to(folder).parts:
            continue
        names_no_type = part_of(Path(path).resolve(), engine_root) in (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME)
        problems = file_problems(parse_python(path), [label for label in labels if label], content_types if names_no_type else ())
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, path), line, message) for line, message in problems)
    return findings
