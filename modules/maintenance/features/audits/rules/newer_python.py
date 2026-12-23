"""The audit `newer_python`: each line of Python code that the oldest version which runs the engine cannot read or cannot run: a newer form of the language, a union of types written with `|` where the code evaluates it, and a newer name, method, or argument of the standard library. Code that asks for the version, or says what happens without the newer part, is right."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import io
import tokenize
from pathlib import Path
from typing import Dict, FrozenSet, Iterator, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

from .findings import Finding
from .files import relative_name
from .newer_names import FEWER_ARGUMENTS, NEWER_ARGUMENTS, NEWER_BUILTINS, NEWER_METHODS, NEWER_MODULE_NAMES, Version
from .python_code import FUNCTION_NODES, TYPE_CHECKING_NAME, VERSION_NAME, imports_of, last_name, names_used, nodes_of, parse_python
from .python_scopes import imported_names

# TYPES ---------------------------------------------------------------- #

# A line of a file, and what is newer there.
Problem = Tuple[int, str]


class NewerParts(NamedTuple):
    """What came after the oldest version: the full names, built-in ones included, the names of methods, and the arguments by their function, each with its first version."""

    names: Mapping[str, Version]
    methods: Mapping[str, Version]
    arguments: Mapping[Tuple[str, str], Version]


# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "newer_python"

# The statements and expressions of a newer version, by the name of their node, which an older Python does not have.
NEWER_NODES: Dict[str, Tuple[str, Version]] = {
    "Match": ("a match statement", (3, 10)),
    "TryStar": ("except*", (3, 11)),
    "TypeAlias": ("a type statement", (3, 12)),
    "TemplateStr": ("a template string", (3, 14)),
}
TYPE_PARAMETERS = ("type parameters", (3, 12))
STARRED_INDEX = ("a starred expression in an index", (3, 11))
STARRED_ANNOTATION = ("a starred annotation", (3, 11))
STARRED_COMPREHENSION = ("an unpacking in a comprehension", (3, 15))
NAMED_INDEX = ("a := without parentheses in an index", (3, 10))
LAZY_IMPORT = ("a lazy import", (3, 15))
FREE_TEXT_VALUE = ("a value of an f-string that holds the string's own quote, a backslash, a comment, or a line break", (3, 12))
UNION = ("a union of types written with |, evaluated when the code runs", (3, 10))

FUTURE_MODULE = "__future__"
ANNOTATIONS_FEATURE = "annotations"
TYPING_MODULE = "typing"
BUILT_IN_TYPES = frozenset({"bool", "bytes", "complex", "dict", "float", "frozenset", "int", "list", "object", "set", "str", "tuple", "type"})
# The calls that take a type, each with the place of that argument.
TYPE_TAKING_CALLS = {"cast": 0, "isinstance": 1, "issubclass": 1}

# The errors by which code finds that a newer part is absent, and the call that asks for it.
ABSENCE_ERRORS = frozenset({"AttributeError", "BaseException", "Exception", "ImportError", "ModuleNotFoundError", "NameError", "TypeError"})
ASKING_CALL = "hasattr"
LEAVING = (ast.Continue, ast.Raise, ast.Return)
EXIT_CALL = "exit"

NEWER_MESSAGE = "uses {part}, which Python {first} brought, and the engine runs on Python {oldest}"

# HELPERS ---------------------------------------------------------------- #


def version_text(version: Sequence[int]) -> str:
    """Give a version as text."""
    return ".".join(map(str, version))


def newer_parts(minimum_version: Tuple[int, ...]) -> NewerParts:
    """Give what the standard library gained after a version."""
    names = {name: version for version, listed in NEWER_BUILTINS.items() for name in listed.split()}
    names.update({f"{module}.{name}": version for version, modules in NEWER_MODULE_NAMES.items() for module, listed in modules.items() for name in listed.split()})
    methods = {name: version for version, listed in NEWER_METHODS.items() for name in listed.split()}
    arguments = {(function, name): version for version, functions in NEWER_ARGUMENTS.items() for function, listed in functions.items() for name in listed.split()}
    return NewerParts(*({key: version for key, version in part.items() if version > tuple(minimum_version)} for part in (names, methods, arguments)))


def asks_for_newer(test: ast.AST) -> bool:
    """Tell whether a condition asks for the version of Python or for a part of it."""
    return VERSION_NAME in names_used(test) or any(isinstance(node, ast.Call) and last_name(node.func) == ASKING_CALL for node in ast.walk(test))


def leaves(statement: ast.stmt) -> bool:
    """Tell whether a statement ends the run of the ones after it."""
    return isinstance(statement, LEAVING) or (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call) and last_name(statement.value.func) == EXIT_CALL)


def guarded_nodes(tree: ast.Module) -> FrozenSet[int]:
    """Give the ids of the nodes that only a version which has the newer part runs, or whose failure the code handles: what an `if` on the version holds, what follows one that leaves, the body of a `try` that handles the absence, and what only a type checker reads."""
    roots: List[ast.AST] = []
    for node in nodes_of(tree):
        if isinstance(node, (ast.If, ast.IfExp)) and (asks_for_newer(node.test) or last_name(node.test) == TYPE_CHECKING_NAME):
            roots.append(node)
        elif isinstance(node, ast.BoolOp) and asks_for_newer(node.values[0]):
            roots.append(node)
        elif isinstance(node, ast.Try) and any(handler.type is None or ABSENCE_ERRORS & set(names_used(handler.type)) for handler in node.handlers):
            roots.extend(node.body)
        for block in (getattr(node, field, None) for field in ("body", "orelse")):
            if isinstance(block, list):
                places = [place for place, part in enumerate(block) if isinstance(part, ast.If) and asks_for_newer(part.test) and leaves(part.body[-1])]
                roots.extend(block[places[0] :] if places else [])
    return frozenset(id(node) for root in roots for node in ast.walk(root))


# CORE - LANGUAGE ---------------------------------------------------------------- #


def is_in_parentheses(node: ast.Tuple, text: str) -> bool:
    """Tell whether the source of a tuple states its parentheses."""
    source = ast.get_source_segment(text, node) or ""
    return source.startswith("(") and source.endswith(")") and (node.elts[-1].end_lineno, node.elts[-1].end_col_offset) != (node.end_lineno, node.end_col_offset)


def newer_form(node: ast.AST, text: str) -> Optional[Tuple[str, Version]]:
    """Give the newer form of the language that a node is, with its first version, or None."""
    name = type(node).__name__
    if name in NEWER_NODES:
        return NEWER_NODES[name]
    if getattr(node, "type_params", None):
        return TYPE_PARAMETERS
    if getattr(node, "is_lazy", 0):
        return LAZY_IMPORT
    if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Tuple) and any(isinstance(part, ast.Starred) for part in node.slice.elts):
        return None if is_in_parentheses(node.slice, text) else STARRED_INDEX
    if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.NamedExpr):
        lines = text.splitlines()
        before = lines[node.slice.lineno - 1].encode()[: node.slice.col_offset].rstrip()
        return NAMED_INDEX if before.endswith(b"[") else None
    if isinstance(node, ast.arg) and isinstance(node.annotation, ast.Starred):
        return STARRED_ANNOTATION
    if isinstance(node, (ast.GeneratorExp, ast.ListComp, ast.SetComp)) and isinstance(node.elt, ast.Starred):
        return STARRED_COMPREHENSION
    return STARRED_COMPREHENSION if isinstance(node, ast.DictComp) and (node.key is None or node.value is None) else None


def free_text_lines(text: str) -> Iterator[int]:
    """Give the line of each value of an f-string that holds what an older Python does not read there. A Python that does not split an f-string into tokens reads no such file at all."""
    starts, ends = ({getattr(tokenize, f"{kind}STRING_{edge}", None) for kind in "FT"} - {None} for edge in ("START", "END"))
    middles = {getattr(tokenize, f"{kind}STRING_MIDDLE", None) for kind in "FT"} - {None}
    quotes: List[str] = []
    try:
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            holding = quotes[:-1] if token.type in middles | ends else quotes
            is_free = any(quote in token.string or "\\" in token.string or token.type == tokenize.COMMENT or (token.type == tokenize.NL and len(quote) == 1) for quote in holding)
            if is_free:
                yield token.start[0]
            if token.type in starts:
                quotes.append(token.string.lstrip("fFrRtTbB"))
            elif token.type in ends:
                quotes.pop()
    except (SyntaxError, tokenize.TokenError):
        return


def language_problems(tree: ast.Module, text: str) -> Iterator[Tuple[int, str, Version]]:
    """Give each line that holds a newer form of the language, with the form and its first version."""
    for node in nodes_of(tree):
        form = newer_form(node, text)
        if form:
            yield (getattr(node, "lineno", 1), *form)
    yield from ((line, *FREE_TEXT_VALUE) for line in free_text_lines(text))


def refused_line(text: str, minimum_version: Tuple[int, ...]) -> Optional[Problem]:
    """Give the line at which a text is no Python of a version, with the reason, or None."""
    try:
        ast.parse(text, feature_version=tuple(minimum_version[:2]))
    except SyntaxError as error:
        return error.lineno or 1, f"is no code that Python {version_text(minimum_version)} reads: {error.msg}"
    return None


# CORE - UNIONS ---------------------------------------------------------------- #


def evaluated_annotations(tree: ast.Module) -> List[ast.AST]:
    """List the annotations that Python evaluates when the code runs: none under the `annotations` future import, and never that of a local name."""
    if any(name.parts == (FUTURE_MODULE,) and ANNOTATIONS_FEATURE in name.members for name in imports_of(tree)):
        return []
    local = {id(part) for node in nodes_of(tree) if isinstance(node, FUNCTION_NODES) for part in _own_statements(node) if isinstance(part, ast.AnnAssign) and isinstance(part.target, ast.Name)}
    found = [node.annotation for node in nodes_of(tree) if isinstance(node, ast.arg) or (isinstance(node, ast.AnnAssign) and id(node) not in local)]
    found.extend(node.returns for node in nodes_of(tree) if isinstance(node, FUNCTION_NODES))
    return [annotation for annotation in found if annotation is not None]


def _own_statements(function: ast.AST) -> Iterator[ast.AST]:
    """Give the nodes of a function, those of a class inside it left out, whose annotations are evaluated."""
    waiting = list(ast.iter_child_nodes(function))
    while waiting:
        node = waiting.pop()
        yield node
        waiting.extend(() if isinstance(node, ast.ClassDef) else ast.iter_child_nodes(node))


def names_a_type(node: ast.AST, imported: Mapping[str, str]) -> bool:
    """Tell whether one side of a `|` is surely a type: None, a built-in type, or a name of `typing`, with its arguments or without."""
    if isinstance(node, ast.Subscript):
        node = node.value
    if isinstance(node, ast.Constant):
        return node.value is None
    full = full_name(node, imported)
    return full in BUILT_IN_TYPES or full.startswith(f"{TYPING_MODULE}.")


def unions(tree: ast.Module, imported: Mapping[str, str]) -> Iterator[ast.BinOp]:
    """Give each union of types that is evaluated when the code runs."""
    annotations = [node for annotation in evaluated_annotations(tree) for node in ast.walk(annotation)]
    unread = {id(node) for part in nodes_of(tree) for annotation in (getattr(part, "annotation", None), getattr(part, "returns", None)) if annotation is not None for node in ast.walk(annotation)}
    taken = [call.args[place] for call in nodes_of(tree) if isinstance(call, ast.Call) for place in [TYPE_TAKING_CALLS.get(last_name(call.func))] if place is not None and len(call.args) > place]
    certain = {id(node) for node in annotations} | {id(node) for part in taken for node in ast.walk(part)}
    for node in nodes_of(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            if id(node) in certain or (id(node) not in unread and any(names_a_type(side, imported) for side in (node.left, node.right))):
                yield node


# CORE - LIBRARY ---------------------------------------------------------------- #


def full_name(node: ast.AST, imported: Mapping[str, str]) -> str:
    """Give the full name of what a name or an attribute of a module stands for, by the imports of its file, or the name itself, or an empty text."""
    if isinstance(node, ast.Attribute):
        base = full_name(node.value, imported) if isinstance(node.value, (ast.Attribute, ast.Name)) else ""
        return f"{base}.{node.attr}" if base else ""
    return imported.get(node.id, node.id) if isinstance(node, ast.Name) else ""


def own_names(tree: ast.Module) -> Set[str]:
    """Give each name that a file gives a meaning of its own: a definition, an assignment, or an argument."""
    defined = {node.name for node in nodes_of(tree) if isinstance(node, (*FUNCTION_NODES, ast.ClassDef))}
    return defined | {node.id for node in nodes_of(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)} | {node.arg for node in nodes_of(tree) if isinstance(node, ast.arg)}


def call_problems(call: ast.Call, name: str, newer: NewerParts, minimum_version: Tuple[int, ...]) -> Iterator[Tuple[int, str, Version]]:
    """Give each newer argument of a call, and a call with fewer arguments than the oldest version needs, from the full name of the function, or a dot and the name of a method."""
    for keyword in call.keywords:
        version = newer.arguments.get((name, keyword.arg or ""))
        if version:
            yield call.lineno, f"the argument {keyword.arg} of {name.lstrip('.')}", version
    needed, version = FEWER_ARGUMENTS.get(name, (0, (0, 0)))
    if len(call.args) < needed and version > tuple(minimum_version) and not call.keywords and not any(isinstance(part, ast.Starred) for part in call.args):
        yield call.lineno, f"{name.lstrip('.')} with fewer than {needed} arguments", version


def library_problems(tree: ast.Module, newer: NewerParts, minimum_version: Tuple[int, ...]) -> Iterator[Tuple[int, str, Version, int]]:
    """Give each use of a newer part of the standard library, with its first version and the id of its node. An import is a use of each name that it takes."""
    imported, own = imported_names(tree), own_names(tree)
    for node in nodes_of(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)) and not getattr(node, "level", 0):
            start = f"{node.module}." if isinstance(node, ast.ImportFrom) else ""
            for name in (start + alias.name for alias in node.names):
                # The first module on the way that is newer stands for all below it.
                version = newer.names.get(name) or newer.names.get(start.rstrip(".")) if "." in name else None
                if version:
                    yield node.lineno, name, version, id(node)
        elif isinstance(node, (ast.Attribute, ast.Name)) and isinstance(node.ctx, ast.Load):
            is_own = isinstance(node, ast.Name) and (node.id in own or node.id in imported)
            name = "" if is_own else full_name(node, imported)
            is_of_a_module = isinstance(node, ast.Name) or name.split(".")[0] in {full.split(".")[0] for full in imported.values()}
            if name in newer.names and is_of_a_module:
                yield node.lineno, name, newer.names[name], id(node)
        elif isinstance(node, ast.Call):
            name = full_name(node.func, imported)
            is_member = isinstance(node.func, ast.Attribute) and name.split(".")[0] not in {full.split(".")[0] for full in imported.values()}
            member = last_name(node.func)
            if is_member and member in newer.methods and member not in own:
                yield node.lineno, f"the method {member}", newer.methods[member], id(node)
            if is_member or name not in own:
                yield from ((*problem, id(node)) for problem in call_problems(node, f".{member}" if is_member else name, newer, minimum_version))


# CORE - NEWER PYTHON ---------------------------------------------------------------- #


def file_problems(path: Path, newer: NewerParts, minimum_version: Tuple[int, ...]) -> List[Problem]:
    """List the lines of one file that need a newer Python, each part once for a line. A file that no version at hand reads has one, at the place where it breaks."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return []
    tree = parse_python(path)
    imported, guarded = imported_names(tree), guarded_nodes(tree)
    found = list(language_problems(tree, text))
    found.extend((node.lineno, *UNION) for node in unions(tree, imported) if id(node) not in guarded)
    found.extend((line, part, version) for line, part, version, node in library_problems(tree, newer, minimum_version) if node not in guarded)
    oldest = version_text(minimum_version)
    problems = [(line, NEWER_MESSAGE.format(part=part, first=version_text(version), oldest=oldest)) for line, part, version in found if version > tuple(minimum_version)]
    refused = refused_line(text, minimum_version) if not problems else None
    return sorted(set(problems)) if problems else [refused] if refused else []


def newer_python_findings(files: Sequence[Path], folder: Path, minimum_version: Tuple[int, ...]) -> List[Finding]:
    """Report each line of the Python files that the oldest version, given as numbers, cannot read or run, with each path relative to the folder."""
    newer = newer_parts(minimum_version)
    return [Finding(AUDIT_NAME, relative_name(folder, path), line, problem) for path in files for line, problem in file_problems(path, newer, minimum_version)]
