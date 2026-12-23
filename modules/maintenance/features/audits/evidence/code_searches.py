"""The functions of an index of code that a judged question is about: those that meet or raise a failure, those that report a problem, those that keep a second name or an older form, and the tests whose assertions are weak."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
import tokenize
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Set, Tuple

from .code_units import CodeFile, CodeIndex, CodeUnit, FoundNodes, assigned_names, is_docstring
from .excerpts import excerpt
from .path_searches import argument_parameters, calls_in
from .pieces import Place
from ..rules.python_code import FUNCTION_NODES, comments_in, last_name, names_used

# CONSTANTS ---------------------------------------------------------------- #

# What limits a size or a number of things: the comparisons of an order, and the names of a cap.
ORDER_NODES = (ast.Gt, ast.GtE, ast.Lt, ast.LtE)
LENGTH_NAME = "len"
LIMIT_NAME = re.compile(r"(?:^|_)(?:caps?|limits?|max(?=_)|maximum|most(?=_))(?:_|$)", re.IGNORECASE)

# The keys of a profile and a module.json that say which modules and features are on, and what is named for them.
SWITCH_KEYS = frozenset({"FEATURES_KEY", "LOAD_ORDER_KEY"})
SWITCHED_NAME = re.compile(r"(?:^|_)(?:features|load_order|options)$")
PUTTING_METHODS = frozenset({"add", "append", "extend", "insert", "setdefault", "update"})

EXIT_CALLS = frozenset({"SystemExit", "_exit", "exit", "quit"})
SUPPRESS_NAME = "suppress"
PARSER_ERROR = "error"
PRINT_NAME = "print"
ERROR_STREAM = "stderr"

# A report of a problem: a call or a method handed on, `add` or `extend` of what is named for issues.
REPORTING_METHODS = frozenset({"add", "extend"})
ISSUE_NAME = re.compile(r"issue", re.IGNORECASE)
PROBLEM_NAME = re.compile(r"issue|message|note|problem|reason|refusal|text|warning|^line$", re.IGNORECASE)
PROBLEM_PART = re.compile(r"(?:^|_)(?:issue|problem|refusal|warning)s?(?:_|$)")
ABSENCE = re.compile(r"\b(?:absent|cannot|could|lacks?|missing|no|not|without)\b")
TEXT_NAME = re.compile(r"^[A-Z_]*(?:ISSUE|LINE|MESSAGE|PROBLEM|REASON|TEXT|WARNING)S?$")

# The words by which a comment speaks of an older form.
OLDER_FORM = re.compile(
    r"\b(?:alias(?:es)?|backwards?|compat\w*|deprecat\w*|fall(?:s|ing)? ?-?back|formerly|former|for now|legacy|migrat\w+|no longer|obsolete|old|older|once called|previously|renamed|shims?|still (?:accepts?|reads?|supports?|works)|superseded|used to be|was called)\b",
    re.IGNORECASE,
)
IMPORT_ERRORS = frozenset({"AttributeError", "ImportError", "ModuleNotFoundError"})
LOOKUP_METHOD = "get"
LOOKUP_QUESTION = "hasattr"
NAME_PATTERN = re.compile(r"__getattr__$")
SMALLEST_COMMENT_LINES = 3

# The assertions that a wrong value passes as long as it is there, or is not.
WEAK_ASSERTIONS = frozenset({"assertFalse", "assertIsInstance", "assertIsNone", "assertIsNotNone", "assertTrue"})
ASSERTION_START = "assert"
TEST_START = "test"

# HELPERS ---------------------------------------------------------------- #


def body_of(unit: CodeUnit) -> List[ast.stmt]:
    """Give the statements of a function without its docstring."""
    body = list(unit.node.body) if unit.is_function else []
    return body[1:] if body and is_docstring(body[0]) else body


def comment_lines(file: CodeFile) -> Dict[int, str]:
    """Give the text of each comment of a file by its line."""
    text = "\n".join(file.lines) + "\n"
    try:
        return dict(comments_in(text))
    except (tokenize.TokenError, SyntaxError):
        return {}


def docstring_lines(file: CodeFile) -> Dict[int, str]:
    """Give the text of each line of the docstrings of a file by its line."""
    holders = (ast.Module, ast.ClassDef, *FUNCTION_NODES)
    stated = [node.body[0] for node in ast.walk(file.tree) if isinstance(node, holders) and node.body and is_docstring(node.body[0])]
    return {number: file.lines[number - 1] for node in stated for number in range(node.lineno, node.end_lineno + 1)}


# CORE - LIMITS ---------------------------------------------------------------- #


def limit_nodes(unit: CodeUnit) -> List[ast.AST]:
    """List the nodes by which a function limits a size or a number of things: a cut to a size, a comparison of a length with a size, and each use of a name for a cap or a limit."""
    found: List[ast.AST] = []
    for node in ast.walk(unit.node) if unit.is_function else ():
        is_cut = isinstance(node, ast.Slice) and node.lower is None and _is_size(node.upper)
        is_length_check = isinstance(node, ast.Compare) and last_name(getattr(node.left, "func", None)) == LENGTH_NAME and isinstance(node.ops[0], ORDER_NODES) and _is_size(node.comparators[0])
        if is_cut or is_length_check or LIMIT_NAME.search(last_name(node)):
            found.append(node)
    return found


def _is_size(node: Optional[ast.AST]) -> bool:
    """Tell whether a node can be a size that something is held to: a name, or a number above one."""
    return isinstance(node, (ast.Attribute, ast.Name)) or (isinstance(node, ast.Constant) and isinstance(node.value, int) and node.value > 1)


# CORE - FAILURES ---------------------------------------------------------------- #


def failure_nodes(unit: CodeUnit) -> List[ast.AST]:
    """List the nodes by which a unit catches or raises an error, ends the process, or limits a number of things, with the statements that a catch guards and those that answer it."""
    found = limit_nodes(unit)
    for node in ast.walk(unit.node):
        if isinstance(node, (ast.Assert, ast.Raise)):
            found.append(node)
        elif isinstance(node, ast.Try):
            found.extend([node, *node.body, *(statement for handler in node.handlers for statement in handler.body), *node.finalbody])
        elif isinstance(node, ast.With) and any(last_name(getattr(item.context_expr, "func", None)) == SUPPRESS_NAME for item in node.items):
            found.extend([node, *node.body])
        elif isinstance(node, ast.Call) and _ends_process(node):
            found.append(node)
    return found


def _ends_process(call: ast.Call) -> bool:
    """Tell whether a call ends the process: an exit, or the error of a parser of arguments."""
    is_parser_error = isinstance(call.func, ast.Attribute) and call.func.attr == PARSER_ERROR and "parser" in last_name(call.func.value)
    return is_parser_error or last_name(call.func) in EXIT_CALLS


# CORE - SWITCHES ---------------------------------------------------------------- #


def switch_nodes(unit: CodeUnit) -> List[ast.AST]:
    """List the nodes by which a function reads which modules or features are on, or sets one of them or an option: a key of the switches, a value put under a name, and a method that adds to them."""
    found: List[ast.AST] = []
    for node in ast.walk(unit.node) if unit.is_function else ():
        is_key = isinstance(node, (ast.Attribute, ast.Name)) and last_name(node) in SWITCH_KEYS
        is_set = isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store) and SWITCHED_NAME.search(last_name(node.value))
        is_put = isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in PUTTING_METHODS and SWITCHED_NAME.search(last_name(node.func.value))
        if is_key or is_set or is_put:
            found.append(node)
    return found


# CORE - ISSUES ---------------------------------------------------------------- #


def reported_messages(unit: CodeUnit) -> List[ast.AST]:
    """Give the message of each issue that a unit adds itself, the method where a unit hands `add` on without calling it, and what a unit prints as an error."""
    called = {id(node.func): node for node in ast.walk(unit.node) if isinstance(node, ast.Call)}
    messages: List[ast.AST] = []
    for node in ast.walk(unit.node):
        if isinstance(node, ast.Attribute) and node.attr in REPORTING_METHODS and ISSUE_NAME.search(last_name(node.value)):
            call = called.get(id(node))
            messages.append(call.args[-1] if call is not None and call.args else node)
        elif isinstance(node, ast.Call) and last_name(node.func) == PRINT_NAME and any(last_name(keyword.value) == ERROR_STREAM for keyword in node.keywords):
            messages.extend(node.args)
    return messages


def message_parameters(unit: CodeUnit, messages: Iterable[ast.AST]) -> Set[str]:
    """Give the parameters of a unit that a message is made of: the whole message, or a part named for a problem."""
    names = [name for message in messages for name in ([message.id] if isinstance(message, ast.Name) else filter(PROBLEM_NAME.search, names_used(message)))]
    return set(unit.parameters) & set(names)


def issue_units(index: CodeIndex) -> FoundNodes:
    """Give the units that add an issue or hand a message to one that adds it, each with its messages, those that state the text of a problem, each with its texts, and those that limit a size, each with the nodes that do so."""
    units = index.units
    messages: FoundNodes = {unit: nodes for unit in units for nodes in [reported_messages(unit)] if nodes}
    taken = {unit: message_parameters(unit, nodes) for unit, nodes in messages.items()}
    callers: Dict[CodeUnit, List[Tuple[CodeUnit, ast.Call]]] = {}
    for unit in units:
        for call in calls_in(unit):
            for other in index.reached_by(unit, call.func):
                callers.setdefault(other, []).append((unit, call))
    waiting = [unit for unit in messages if taken[unit]]
    while waiting:
        helper = waiting.pop()
        for unit, call in callers.get(helper, []):
            given = [argument for name, argument in argument_parameters(helper, call) if name in taken[helper]]
            new = message_parameters(unit, given) - taken.setdefault(unit, set())
            known = set(map(id, messages.get(unit, ())))
            messages.setdefault(unit, []).extend(argument for argument in given if id(argument) not in known)
            taken[unit] |= new
            waiting.extend([unit] if new else [])
    texts = {unit: [*(problem_texts(unit) if states_problem(unit) else ()), *limit_nodes(unit)] for unit in units}
    return {unit: [*messages.get(unit, ()), *texts.get(unit, ())] for unit in units if messages.get(unit) or texts.get(unit)}


def states_problem(unit: CodeUnit) -> bool:
    """Tell whether a unit is named for a problem, holds one under such a name, raises an error with a text, says that something is absent, or returns several values, one of which is None or the last of which states a text."""
    if any(PROBLEM_PART.search(name) for name in (unit.short_name, *names_used(unit.node))):
        return True
    raised = [part for node in ast.walk(unit.node) if isinstance(node, ast.Raise) for part in ast.walk(node)]
    if any(map(is_said, raised)) or any(is_said(node) and ABSENCE.search(node.value) for node in problem_texts(unit)):
        return True
    results = [node.value.elts for node in ast.walk(unit.node) if isinstance(node, ast.Return) and isinstance(node.value, ast.Tuple) and len(node.value.elts) > 1]
    return any(any(isinstance(value, ast.Constant) and value.value is None for value in values) or any(map(is_said, ast.walk(values[-1]))) for values in results)


def is_said(node: ast.AST) -> bool:
    """Tell whether a node is a text with a space in it, as a message is."""
    return isinstance(node, ast.Constant) and isinstance(node.value, str) and " " in node.value.strip()


def problem_texts(unit: CodeUnit) -> List[ast.AST]:
    """List the nodes of a function that can be the text of a problem: a text with a space in it outside its docstring, and a constant that holds one or is named for one."""
    said = {name for statement in unit.file.tree.body if any(map(is_said, ast.walk(statement))) for name in assigned_names(statement)}
    nodes = [node for statement in body_of(unit) for node in ast.walk(statement)]
    return [node for node in nodes if is_said(node) or (isinstance(node, (ast.Attribute, ast.Name)) and (TEXT_NAME.search(last_name(node)) or last_name(node) in said))]


# CORE - OLDER FORMS ---------------------------------------------------------------- #


def second_names(file: CodeFile) -> List[Tuple[int, int]]:
    """List the lines, first and last, of each statement that gives a second name to what has one: a name bound to another name, and an import under another name."""
    found: List[Tuple[int, int]] = []
    for unit in file.units:
        value = getattr(unit.node, "value", None)
        if not unit.is_function and assigned_names(unit.node) and isinstance(value, (ast.Attribute, ast.Name)):
            found.append((unit.first_line, unit.last_line))
    for node in ast.walk(file.tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)) and any(alias.asname and alias.asname != alias.name for alias in node.names):
            found.append((node.lineno, node.end_lineno))
    return sorted(found)


def only_passes_on(unit: CodeUnit) -> bool:
    """Tell whether a function does nothing but call another with its own parameters as they are, in their order."""
    body = body_of(unit)
    value = getattr(body[0], "value", None) if len(body) == 1 and isinstance(body[0], (ast.Expr, ast.Return)) else None
    if not isinstance(value, ast.Call) or not unit.parameters:
        return False
    given = [*value.args, *(keyword.value for keyword in value.keywords)]
    return [last_name(argument) if isinstance(argument, ast.Name) else "" for argument in given] == unit.parameters


def looks_up_two_names(unit: CodeUnit) -> bool:
    """Tell whether a unit asks for a second key or name where the first is absent, or asks whether an object has a name at all."""
    for node in ast.walk(unit.node):
        if isinstance(node, ast.Call):
            name = last_name(node.func)
            if name == LOOKUP_QUESTION or (name == LOOKUP_METHOD and len(node.args) == 2 and _is_lookup(node.args[1])):
                return True
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or) and sum(map(_is_lookup, node.values)) > 1:
            return True
        if isinstance(node, ast.ExceptHandler) and node.type is not None and IMPORT_ERRORS & set(names_used(node.type)):
            return True
    return NAME_PATTERN.search(unit.name) is not None


def _is_lookup(node: ast.AST) -> bool:
    """Tell whether a node looks a stated key up in an object."""
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == LOOKUP_METHOD and bool(node.args)


def older_form_places(file: CodeFile) -> List[Tuple[Place, ...]]:
    """Give the places of a file that can support an older form: its statements that give a second name as one group, then each function that passes a call on, looks two names up, or is spoken of as an older form, and each such comment outside a function with the lines below it."""
    statements = second_names(file)
    spoken = sorted(number for number, text in {**docstring_lines(file), **comment_lines(file)}.items() if OLDER_FORM.search(text))
    groups: List[Tuple[Place, ...]] = []
    if statements:
        groups.append(tuple(Place(file.label, first, last, file.text_of_lines(range(first, last + 1))) for first, last in statements))
    inside: Set[int] = set()
    for unit in file.functions:
        own = set(range(unit.first_line, unit.last_line + 1))
        inside |= own
        if own & set(spoken) or only_passes_on(unit) or looks_up_two_names(unit):
            groups.append((unit.place,))
    outside = [number for number in spoken if number not in inside]
    covered = 0
    for number in outside:
        if number > covered:
            covered = min(number + SMALLEST_COMMENT_LINES - 1, len(file.lines))
            groups.append((Place(file.label, number, covered, file.text_of_lines(range(number, covered + 1))),))
    return groups


# CORE - TESTS ---------------------------------------------------------------- #


def helpers_of(unit: CodeUnit) -> List[CodeUnit]:
    """List the functions of a test's file that it uses, at any distance, in the order of the file."""
    by_name = {other.short_name: other for other in unit.file.functions if not other.short_name.startswith(TEST_START)}
    found: Set[CodeUnit] = set()
    waiting = [unit]
    while waiting:
        for name in names_used(waiting.pop().node):
            other = by_name.get(name)
            if other is not None and other is not unit and other not in found:
                found.add(other)
                waiting.append(other)
    return [other for other in unit.file.functions if other in found]


def test_units(file: CodeFile) -> List[CodeUnit]:
    """List the tests of a file."""
    return [unit for unit in file.functions if unit.short_name.startswith(TEST_START)] if file.is_test else []


def assertion_nodes(unit: CodeUnit) -> List[ast.AST]:
    """List the assertions of a test."""
    return [node for node in ast.walk(unit.node) if isinstance(node, ast.Assert) or (isinstance(node, ast.Call) and last_name(node.func).startswith(ASSERTION_START))]


def asserts_weakly(unit: CodeUnit, helpers: Sequence[CodeUnit]) -> bool:
    """Tell whether each assertion of a test, its helpers' included, only asks whether a value is there or true, or there is none in its file."""
    names = {last_name(getattr(node, "func", None)) for other in (unit, *helpers) for node in assertion_nodes(other)}
    return names <= WEAK_ASSERTIONS


def test_places(index: CodeIndex, whole_chars: int) -> List[Tuple[CodeUnit, bool, Tuple[Place, ...]]]:
    """Give each test with whether it only makes weak assertions, and its places: the test, then the helpers of its file that it uses, each helper of at most `whole_chars` characters whole."""
    found: List[Tuple[CodeUnit, bool, Tuple[Place, ...]]] = []
    for file in index.files.values():
        for unit in test_units(file):
            helpers = helpers_of(unit)
            found.append((unit, asserts_weakly(unit, helpers), (unit.place, *(excerpt(helper, assertion_nodes(helper), whole_chars=whole_chars) for helper in helpers))))
    return found


# CORE - USES ---------------------------------------------------------------- #


def constants_worth(index: CodeIndex, value: str) -> FrozenSet[str]:
    """Give the names that the files outside the tests assign one text to at their top level."""
    return frozenset(
        name
        for file in index.files.values()
        if not file.is_test
        for node in file.tree.body
        if isinstance(getattr(node, "value", None), ast.Constant) and node.value.value == value
        for name in assigned_names(node)
    )


def units_naming(units: Iterable[CodeUnit], value: str, names: FrozenSet[str]) -> FoundNodes:
    """Give the units that state a text, or use one of the names that stand for it, each with the nodes that do so."""
    found = {unit: [node for node in ast.walk(unit.node) if (isinstance(node, ast.Constant) and node.value == value) or last_name(node) in names] for unit in units}
    return {unit: nodes for unit, nodes in found.items() if nodes}
