"""The audit `passing_functions`: each function that only passes its call on to another function, with what it was given, so that its callers could call that one."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .findings import Finding
from .files import relative_name
from .python_code import FUNCTION_NODES, OWN_OBJECTS, UNTITLED_METHOD_PATTERN, WORD_PATTERN, docstring_nodes, last_name, nodes_of, parse_python
from .python_scopes import file_bindings, parameters_of

# TYPES ---------------------------------------------------------------- #

# A call that passes on what a function was given: the function and the call.
Passing = Tuple[ast.AST, ast.Call]

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "passing_functions"

ENTRY_POINT = "main"
# The base and the decorators that say nothing of how a method is called.
PLAIN_BASES = frozenset({"object"})
PLAIN_DECORATORS = frozenset({"classmethod", "staticmethod"})

MESSAGE = "the function {name} only passes its call on to {callee}, which its callers could call"
PART_MESSAGE = "the method {name} only calls {callee} of its own object, whose code could be its own"

# HELPERS ---------------------------------------------------------------- #


def defaults_of(function: ast.AST) -> Dict[str, str]:
    """Give each default of a function by its parameter, as a text that is the same for the same value."""
    stated = function.args
    positional = [*stated.posonlyargs, *stated.args]
    found = dict(zip((argument.arg for argument in reversed(positional)), map(ast.dump, reversed(stated.defaults))))
    found.update({argument.arg: ast.dump(value) for argument, value in zip(stated.kwonlyargs, stated.kw_defaults) if value is not None})
    return found


def only_call(function: ast.AST) -> Optional[ast.Call]:
    """Give the call that is all a function does: its one statement, or the value that its second statement gives back, or None."""
    body = [node for node in function.body if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))]
    value = getattr(body[0], "value", None) if body and isinstance(body[0], (ast.Assign, ast.Expr, ast.Return)) else None
    if len(body) == 2 and isinstance(body[0], ast.Assign) and isinstance(body[1], ast.Return):
        value = value if last_name(body[1].value) and last_name(body[1].value) == last_name(body[0].targets[0]) else None
    elif len(body) != 1 or isinstance(body[0], ast.Assign):
        return None
    value = value.value if isinstance(value, (ast.Await, ast.YieldFrom)) else value
    return value if isinstance(value, ast.Call) else None


def given_names(call: ast.Call) -> List[str]:
    """List the names that a call hands on as they are, with an empty text for anything else."""
    values = [*call.args, *(keyword.value for keyword in call.keywords)]
    return [last_name(value) if isinstance(value, ast.Name) else "" for value in (value.value if isinstance(value, ast.Starred) else value for value in values)]


def adds_a_default(function: ast.AST, call: ast.Call, known: Iterable[ast.AST]) -> bool:
    """Tell whether a function states a default that the function it calls lacks, so that its callers would have to give the value themselves."""
    own = defaults_of(function)
    for other in known if own else ():
        names = [argument.arg for argument in parameters_of(other) if argument.arg not in OWN_OBJECTS]
        given = [*zip(names, call.args), *((keyword.arg, keyword.value) for keyword in call.keywords)]
        theirs = defaults_of(other)
        if all(last_name(value) not in own or own[last_name(value)] == theirs.get(name) for name, value in given):
            return False
    return bool(own)

# CORE - PASSING ---------------------------------------------------------------- #


def reaches_as_given(call: ast.Call, parameters: Sequence[str], places: Set[str], is_method: bool) -> bool:
    """Tell whether the callers of a function reach what it calls without a value of its own: a function by its name, one of a file or a class that is imported, or one of the same object. A method of what they give is none, since the function names what it asks of the value."""
    owner = call.func.value if isinstance(call.func, ast.Attribute) else None
    if owner is None:
        return isinstance(call.func, ast.Name) and call.func.id not in parameters
    if isinstance(owner, ast.Name) and is_method and owner.id in OWN_OBJECTS:
        return True
    while isinstance(owner, ast.Attribute) and not owner.attr.isupper():
        owner = owner.value
    return isinstance(owner, ast.Name) and owner.id in places and not owner.id.isupper()


def passing_functions(tree: ast.Module) -> List[Passing]:
    """List each function of a file that does nothing but call another with all that it was given. A decorator adds something to it, a class with a base can demand it, and a runner or the language calls it by its name."""
    holders = {id(method): node for node in nodes_of(tree) if isinstance(node, ast.ClassDef) for method in node.body}
    places = set(file_bindings(tree))
    found: List[Passing] = []
    for node in nodes_of(tree):
        call = only_call(node) if isinstance(node, FUNCTION_NODES) and node.name != ENTRY_POINT and not UNTITLED_METHOD_PATTERN.match(node.name) else None
        holder = holders.get(id(node))
        is_demanded = holder is not None and any(last_name(base) not in PLAIN_BASES for base in holder.bases)
        if call is None or is_demanded or any(last_name(decorator) not in PLAIN_DECORATORS for decorator in node.decorator_list):
            continue
        names = [argument.arg for argument in parameters_of(node)]
        names = names[1:] if holder is not None and names[:1] and names[0] in OWN_OBJECTS else names
        if sorted(given_names(call)) == sorted(names) and reaches_as_given(call, names, places, holder is not None):
            found.append((node, call))
    return found


def names_a_part(call: ast.Call) -> bool:
    """Tell whether a call is one of a private method of the same object, whose code could be the code of the method that calls it, whoever calls that one."""
    return isinstance(call.func, ast.Attribute) and last_name(call.func.value) in OWN_OBJECTS and call.func.attr.startswith("_")

# CORE - USES ---------------------------------------------------------------- #


def values_used(tree: ast.Module) -> Set[str]:
    """Give each name that a file uses as a value and not to call it, as a table does, and each word that it states as a text, by which code looks a function up."""
    called = {id(node.func) for node in nodes_of(tree) if isinstance(node, ast.Call)}
    names = {last_name(node) for node in nodes_of(tree) if isinstance(node, (ast.Attribute, ast.Name)) and isinstance(node.ctx, ast.Load) and id(node) not in called}
    return names | {node.value for node in nodes_of(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and WORD_PATTERN.fullmatch(node.value) and id(node) not in docstring_nodes(tree)}


def passing_function_findings(files: Sequence[Path], uses: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each function in the Python files that only passes its call on, unless code of the files and the uses (more code files) takes one of its name as a value or gives several classes one, with each path relative to the folder."""
    trees = {path: parse_python(path) for path in dict.fromkeys(map(Path, [*files, *uses]))}
    values = {name for tree in trees.values() for name in values_used(tree)}
    classes = [node for tree in trees.values() for node in nodes_of(tree) if isinstance(node, ast.ClassDef)]
    methods = [method.name for node in classes for method in node.body if isinstance(method, FUNCTION_NODES)]
    defined: Dict[str, List[ast.AST]] = {}
    for tree in trees.values():
        for node in nodes_of(tree):
            if isinstance(node, FUNCTION_NODES):
                defined.setdefault(node.name, []).append(node)
    return [
        Finding(AUDIT_NAME, relative_name(folder, path), function.lineno, (PART_MESSAGE if names_a_part(call) else MESSAGE).format(name=function.name, callee=last_name(call.func)))
        for path in map(Path, files)
        for function, call in passing_functions(trees[path])
        if (names_a_part(call) or (function.name not in values and methods.count(function.name) < 2)) and not adds_a_default(function, call, defined.get(last_name(call.func), ()))
    ]
