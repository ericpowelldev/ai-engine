"""The audit `file_name_literals`: each text in code that types a file or folder name, or a key of a profile, that the engine's names file states."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Iterator, List, Optional, Sequence, Set, Tuple

from baseline.file_names import LIB_FOLDER_NAME

from .findings import Finding, excerpt
from .files import relative_name
from .names_file import COMMON_KEYS, KEY_CONSTANT, NAMES_FILE_LABEL, PLACE_CONSTANT, file_name_values, key_values
from .python_code import KEY_METHODS, PATH_CALLS, docstring_nodes, nodes_of, parse_python, text_of

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "file_name_literals"

# What a value is called that names a file or a folder, and the attributes and the calls that give one of a path.
PLACE_NAME = re.compile(r"(?:^|_)(?:dir|directory|directories|file|folder|parent|part|path|place|root)s?(?:_names?)?$", re.IGNORECASE)
FOLDER_ENTRY_NAME = re.compile(r"(?:^|_)(?:child|entry)$")
PATH_ATTRIBUTES = frozenset({"parent", "parents", "parts"})
NAME_ATTRIBUTES = frozenset({"name", "stem"})
PLACE_CALLS = frozenset({"basename", "dirname", "iterdir", "listdir", "relative_to"})

# The methods of a path, of its name, and of a list of such names that take the name of a file or a folder first.
NAMING_METHODS = frozenset({"add", "append", "discard", "endswith", "glob", "remove", "rglob", "startswith", "with_name"})

# A text that can only be a path from a folder, by its end, its ending, or its pattern, such as `tables/` and `tables/*.json`, and no path of a code file, which names a piece of code.
RELATIVE_PATH = re.compile(r"(?=.*(?:/$|[.*]))[\w.*{}\[\]-]+(?:/[\w.*{}\[\]-]*)+(?<!\.py)")

COMPARING = (ast.Eq, ast.In, ast.NotEq, ast.NotIn)
COLLECTIONS = (ast.List, ast.Set, ast.Tuple)

# HELPERS ---------------------------------------------------------------- #


def called_name(call: ast.Call) -> str:
    """Give the last part of the name of the function that a call names, or an empty text."""
    return call.func.attr if isinstance(call.func, ast.Attribute) else getattr(call.func, "id", "")


def path_part_nodes(tree: ast.AST) -> Set[int]:
    """Give the ids of the nodes that are a part of a path: an operand of `/`, an argument of a call that builds a path, and the value of a constant named for a file, a folder, or a path."""
    found: Set[int] = set()
    for node in nodes_of(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            found.update((id(node.left), id(node.right)))
        elif isinstance(node, ast.Call) and called_name(node) in PATH_CALLS:
            found.update(id(argument) for argument in node.args)
        elif isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and PLACE_CONSTANT.search(target.id) for target in node.targets):
            found.add(id(node.value))
    return found


def names_a_place(node: Optional[ast.AST]) -> bool:
    """Tell whether an expression gives the name of a file or a folder, or several: by what it is called, or by the attribute or the call that gives one."""
    if isinstance(node, (ast.Subscript, ast.Starred)):
        return names_a_place(node.value)
    if isinstance(node, ast.Attribute):
        return node.attr in PATH_ATTRIBUTES or PLACE_NAME.search(node.attr) is not None or (node.attr in NAME_ATTRIBUTES and (names_a_place(node.value) or FOLDER_ENTRY_NAME.search(getattr(node.value, "id", "")) is not None))
    if isinstance(node, ast.Call):
        return called_name(node) in PLACE_CALLS or any(map(names_a_place, node.args[:1])) or (isinstance(node.func, ast.Attribute) and names_a_place(node.func.value))
    if isinstance(node, (ast.GeneratorExp, ast.ListComp, ast.SetComp)):
        return names_a_place(node.elt)
    return isinstance(node, ast.Name) and PLACE_NAME.search(node.id) is not None


def members_of(node: ast.AST) -> List[ast.AST]:
    """List the members of a list, a set, or a tuple that the code states, also inside a call that makes one, or the node itself."""
    if isinstance(node, ast.Call) and called_name(node) in ("frozenset", "list", "set", "tuple") and node.args:
        return members_of(node.args[0])
    return list(node.elts) if isinstance(node, COLLECTIONS) else [node]


def bound_values(node: ast.AST) -> Iterator[Tuple[ast.AST, ast.AST]]:
    """Give each name that a node binds, with the value that it gets or takes its values from: by an assignment, a loop, a default, or a keyword."""
    if isinstance(node, ast.Assign):
        yield from ((target, node.value) for target in node.targets)
    elif isinstance(node, ast.AnnAssign) and node.value is not None:
        yield node.target, node.value
    elif isinstance(node, (ast.For, ast.comprehension)):
        yield node.target, node.iter
    elif isinstance(node, ast.arguments):
        positional = [*node.posonlyargs, *node.args]
        pairs = [*zip(positional[len(positional) - len(node.defaults) :], node.defaults), *((argument, value) for argument, value in zip(node.kwonlyargs, node.kw_defaults) if value is not None)]
        yield from ((ast.Name(argument.arg, ast.Load()), value) for argument, value in pairs)
    elif isinstance(node, ast.keyword) and node.arg:
        yield ast.Name(node.arg, ast.Load()), node.value


def named_place_nodes(tree: ast.AST, path_parts: Set[int]) -> Set[int]:
    """Give the ids of the nodes that stand for the name of a file or a folder: what is compared with one, what a method of one takes, and what a name gets that is called one, or that holds one or builds a path in the same function."""
    found: Set[int] = set()
    for scope in (tree, *(node for node in nodes_of(tree) if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)))):
        nodes = nodes_of(scope)
        bound = [pair for node in nodes for pair in bound_values(node)]
        built_with = {node.id for node in nodes if isinstance(node, ast.Name) and id(node) in path_parts}
        given_places = {member.id for target, value in bound if names_a_place(value) for member in members_of(target) if isinstance(member, ast.Name)}
        local = built_with | given_places if scope is not tree else set()

        def is_a_place(node: ast.AST) -> bool:
            """Tell whether an expression gives such a name, also by what the function kept."""
            return names_a_place(node) or (isinstance(node, ast.Name) and node.id in local)

        given = [value for target, value in bound if is_a_place(target)]
        for node in nodes:
            if isinstance(node, ast.Compare) and all(isinstance(operation, COMPARING) for operation in node.ops):
                sides = [node.left, *node.comparators]
                given.extend(sides if any(map(is_a_place, sides)) else [])
            elif isinstance(node, ast.Call) and called_name(node) in NAMING_METHODS and isinstance(node.func, ast.Attribute) and is_a_place(node.func.value):
                given.extend(node.args[:1])
        found.update(id(member) for value in given for member in members_of(value))
    return found


def key_nodes(tree: ast.AST) -> Set[int]:
    """Give the ids of the nodes that stand for a key: what an object is read, asked, or written by, and what a value is compared with."""
    found: Set[int] = set()
    for node in nodes_of(tree):
        if isinstance(node, ast.Subscript):
            found.add(id(node.slice.value if type(node.slice).__name__ == "Index" else node.slice))
        elif isinstance(node, ast.Call) and called_name(node) in KEY_METHODS:
            found.update(map(id, node.args[:1]))
        elif isinstance(node, ast.Dict):
            found.update(id(key) for key in node.keys if key is not None)
        elif isinstance(node, ast.Compare) and all(isinstance(operation, COMPARING) for operation in node.ops):
            found.update(id(member) for side in (node.left, *node.comparators) for member in members_of(side))
        elif isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and KEY_CONSTANT.search(target.id) for target in node.targets):
            found.add(id(node.value))
    return found


def listed_nodes(tree: ast.AST, words: Set[str]) -> Set[int]:
    """Give the ids of the texts in each list, set, or tuple that states two or more of the words."""
    found: Set[int] = set()
    for node in nodes_of(tree):
        texts = [member for member in node.elts if isinstance(member, ast.Constant) and isinstance(member.value, str) and member.value in words] if isinstance(node, COLLECTIONS) else []
        if len({text.value for text in texts}) > 1:
            found.update(map(id, texts))
    return found


def is_plain_word(name: str) -> bool:
    """Tell whether a name is one plain word, such as a folder's, which a text can also use for something else."""
    return "." not in name and "/" not in name


def names_in(text: str, names: Set[str]) -> List[str]:
    """List the names with a dot or a slash that a text holds whole, each once, a longer one in place of the shorter one inside it."""
    wanted = sorted((name for name in names if not is_plain_word(name)), key=lambda name: (-len(name), name))
    pattern = r"(?<![\w.-])(?:" + "|".join(map(re.escape, wanted)) + r")(?![\w-]|\.\w)"
    return list(dict.fromkeys(re.findall(pattern, text))) if wanted else []


def typed_names(tree: ast.AST, names: Set[str], keys: Set[str]) -> List[Tuple[int, int, str, str]]:
    """List the line, the column, the name, and the whole text of each place where a syntax tree types one of the names or the keys. A plain word counts only as a part of a path or where it stands for a file, a folder, or a key, and in a list with a second such word."""
    skipped, path_parts = set(docstring_nodes(tree)), path_part_nodes(tree)
    skipped.update(id(piece) for node in nodes_of(tree) if isinstance(node, ast.JoinedStr) for piece in node.values)
    plain = {name for name in names if is_plain_word(name)} - COMMON_KEYS
    listed, places = listed_nodes(tree, plain | keys), path_parts | named_place_nodes(tree, path_parts)
    key_places = key_nodes(tree) | listed
    found: Set[Tuple[int, int, str, str]] = set()
    for node in nodes_of(tree):
        text = "" if id(node) in skipped else text_of(node, {})
        if not text:
            continue
        is_a_place = isinstance(node, ast.JoinedStr) or id(node) in places or id(node) in listed
        first = text.split("/")[:1] if RELATIVE_PATH.fullmatch(text) else []
        typed = [word for word in (text.split("/") if is_a_place else first) if word in plain] + ([text] if text in keys and (id(node) in key_places or not text.isalpha()) else [])
        found.update((node.lineno, node.col_offset, name, text) for name in (*names_in(text, names), *typed))
    return sorted(found)

# CORE - FILE NAME LITERALS ---------------------------------------------------------------- #


def file_name_literal_findings(files: Sequence[Path], folder: Path, names_file: Path) -> List[Finding]:
    """Report each text of the Python files, docstrings left out, that types a name or a key of the names file, never in the names file itself or in the library beside its folder, with each path relative to the folder."""
    names, keys, own = file_name_values(names_file), key_values(names_file), Path(names_file).resolve()
    # The library may not import the names file.
    library = own.parent.parent / LIB_FOLDER_NAME
    findings: List[Finding] = []
    for path in files if names else ():
        place = Path(path).resolve()
        if place != own and library not in place.parents:
            findings.extend(
                Finding(AUDIT_NAME, relative_name(folder, path), line, f"the name {name!r} is typed in place of its constant in {NAMES_FILE_LABEL}, in the text {excerpt(text)!r}")
                for line, _column, name, text in typed_names(parse_python(path), names, keys)
            )
    return findings
