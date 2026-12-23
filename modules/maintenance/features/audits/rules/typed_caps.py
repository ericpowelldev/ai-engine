"""The audit `typed_caps`: each place in code that types the number of a cap on content, where it asks for one or holds a size to one. A soft cap is an option, and the hard cap has one constant."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

from .findings import Finding
from .files import relative_name
from .python_code import FUNCTION_NODES, OWN_OBJECTS, last_name, named_constants, nodes_of, parse_python, value_of
from .python_scopes import parameters_of, shared_constants
from .size_caps import CAP_NAME, SHOWN_NAME, SMALLEST_SIZE, measure_of, plain_names, scopes_with_values

# TYPES ---------------------------------------------------------------- #

# The parameters of each function that take a cap, by the function's name, and all its parameters in their order.
CapParameters = Dict[str, Tuple[List[str], Set[str]]]

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "typed_caps"

# The parameter of a cap, whatever the function does with it.
CAP_PARAMETER = re.compile(r"(?:^|_)caps?$", re.IGNORECASE)
# The one cap that code may state, and the file that states it.
HARD_CAP_NAME = "HARD_CAP"
HARD_CAP_FILE = ("options", "caps.py")
# A number below this one turns a cap off or is a step, and is no size.
SMALLEST_CAP = 2
LOOKUP_METHOD = "get"
CHOOSING_CALLS = frozenset({"int", "max", "min"})

GIVEN_MESSAGE = "gives {callee} the typed number {number} as its {parameter}, and a soft cap is an option"
DEFAULT_MESSAGE = "types the number {number} as the default of the cap {parameter}, and a soft cap is an option"
HELD_MESSAGE = "holds a size of content to the typed number {number}, and a soft cap is an option"

# HELPERS ---------------------------------------------------------------- #


def typed_number(node: Optional[ast.AST], constants: Mapping[str, Any], assigned: Mapping[str, ast.AST]) -> Optional[int]:
    """Give the typed number that an expression can be: one of its choices, a constant, or what a name of the file was given, or None. The hard cap counts as none."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, int) and not isinstance(node.value, bool) and node.value >= SMALLEST_CAP else None
    parts: List[Optional[ast.AST]] = []
    if isinstance(node, (ast.Attribute, ast.Name)):
        name = last_name(node)
        value = constants.get(name)
        if isinstance(value, int) and not isinstance(value, bool) and value >= SMALLEST_CAP:
            return value
        parts = [assigned.get(name)] if isinstance(node, ast.Name) and not isinstance(assigned.get(name), ast.Name) else []
    elif isinstance(node, ast.BoolOp):
        parts = list(node.values)
    elif isinstance(node, ast.IfExp):
        parts = [node.body, node.orelse]
    elif isinstance(node, ast.BinOp):
        value = value_of(node, constants)
        return value if isinstance(value, int) and value >= SMALLEST_CAP else None
    elif isinstance(node, ast.Call):
        parts = list(node.args[1:]) if last_name(node.func) == LOOKUP_METHOD else list(node.args) if last_name(node.func) in CHOOSING_CALLS else []
    return next((number for number in (typed_number(part, constants, assigned) for part in parts) if number is not None), None)


def given_arguments(call: ast.Call, names: Sequence[str]) -> List[Tuple[str, ast.AST]]:
    """Give each argument of a call with the parameter that takes it."""
    return [*zip(names, call.args), *((keyword.arg, keyword.value) for keyword in call.keywords if keyword.arg)]


def measures_last_entry(comparison: ast.Compare) -> bool:
    """Tell whether a comparison measures the last entry of a list, `len(parts[-1])`, as code does that splits a text into parts of one size."""
    sizes = [side.args[0] for side in (comparison.left, *comparison.comparators) if isinstance(side, ast.Call) and side.args]
    return any(isinstance(entry, ast.Subscript) and isinstance(entry.slice, ast.UnaryOp) and value_of(entry.slice, {}) == -1 for entry in sizes)


# CORE - CAPS ---------------------------------------------------------------- #


def cap_parameters(trees: Sequence[ast.Module]) -> CapParameters:
    """Give the functions that take a cap on content: by a parameter of that name, by one that they hand on as a cap, or by one that is named for a limit and holds the length of something."""
    functions = [node for tree in trees for node in nodes_of(tree) if isinstance(node, FUNCTION_NODES)]
    names = {id(node): [argument.arg for argument in parameters_of(node) if argument.arg not in OWN_OBJECTS] for node in functions}
    found: CapParameters = {}
    for node in functions:
        measured = {name for test in ast.walk(node) if isinstance(test, ast.Compare) and measure_of(test, {}) for name in plain_names(test) if CAP_NAME.search(name)}
        taken = {name for name in names[id(node)] if CAP_PARAMETER.search(name) or name in measured}
        if taken:
            found[node.name] = (names[id(node)], taken)
    is_new = True
    while is_new:
        is_new = False
        for node in functions:
            calls = [call for call in ast.walk(node) if isinstance(call, ast.Call) and last_name(call.func) in found]
            handed = {value.id for call in calls for name, value in given_arguments(call, found[last_name(call.func)][0]) if name in found[last_name(call.func)][1] and isinstance(value, ast.Name)}
            known = found.get(node.name, (names[id(node)], set()))
            more = (handed & set(names[id(node)])) - known[1] if known[0] == names[id(node)] else set()
            if more:
                found[node.name] = (known[0], known[1] | more)
                is_new = True
    return found


def problems_of(nodes: Sequence[ast.AST], assigned: Mapping[str, ast.AST], constants: Mapping[str, Any], taking: CapParameters) -> Iterator[Tuple[int, str]]:
    """Give each line among some nodes that types a cap, with what is wrong: in a call that asks for one, as the default of a parameter, or in a comparison with a size."""
    for node in nodes:
        if isinstance(node, ast.Call) and last_name(node.func) in taking:
            names, caps = taking[last_name(node.func)]
            for name, value in given_arguments(node, names):
                number = typed_number(value, constants, assigned) if name in caps else None
                if number is not None:
                    yield value.lineno, GIVEN_MESSAGE.format(callee=last_name(node.func), number=number, parameter=name)
        elif isinstance(node, FUNCTION_NODES):
            stated = node.args
            positional = [*stated.posonlyargs, *stated.args]
            for argument, value in [*zip(reversed(positional), reversed(stated.defaults)), *zip(stated.kwonlyargs, stated.kw_defaults)]:
                number = typed_number(value, constants, {}) if CAP_PARAMETER.search(argument.arg) else None
                if number is not None:
                    yield argument.lineno, DEFAULT_MESSAGE.format(number=number, parameter=argument.arg)
        elif isinstance(node, ast.Compare) and measure_of(node, assigned) and not measures_last_entry(node):
            numbers = [typed_number(side, constants, assigned) for side in (node.left, *node.comparators) if not SHOWN_NAME.search(last_name(side))]
            number = next((number for number in numbers if number is not None and number >= SMALLEST_SIZE), None)
            if number is not None:
                yield node.lineno, HELD_MESSAGE.format(number=number)


def typed_cap_findings(files: Sequence[Path], library: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each line of the Python files that types the number of a cap on content, with the functions of the files and of the engine's library that take one, and each path relative to the folder."""
    judged = [path for path in map(Path, files) if path.parts[-2:] != HARD_CAP_FILE]
    known = list(dict.fromkeys([*judged, *map(Path, library)]))
    constants = {name: value for name, value in shared_constants(known).items() if name != HARD_CAP_NAME}
    taking = cap_parameters([parse_python(path) for path in known])
    findings: List[Finding] = []
    for path in judged:
        tree = parse_python(path)
        problems: Dict[int, str] = {}
        for nodes, assigned in scopes_with_values(tree):
            for line, problem in problems_of(nodes, assigned, {**constants, **named_constants(tree)}, taking):
                problems.setdefault(line, problem)
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, path), line, problem) for line, problem in sorted(problems.items()))
    return findings
