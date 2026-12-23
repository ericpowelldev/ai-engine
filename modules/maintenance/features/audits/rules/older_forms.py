"""The audit `older_forms`: each place that takes a second name for one thing, as support for an older form does: code that reads one key of an object and falls back to another key of it, code that moves a value from one key to another, an option or a command of a script with two names, and a script that a module declares under two names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import posixpath
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

from .findings import Finding
from .files import relative_name
from .python_code import BLOCK_FIELDS, FUNCTION_NODES, KEY_METHODS, last_name, named_constants, parse_python
from .python_scopes import scope_nodes, scopes_of, shared_constants

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class KeyRead:
    """One read of a value by its key: the object that is read, as a text that is the same for the same object, and the keys on the way from it to the value."""

    source: str
    keys: Tuple[str, ...]


# What some statements give a value to, and one read that gives it.
Outcome = Tuple[str, KeyRead]
Pair = Tuple[KeyRead, KeyRead]

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "older_forms"

MOVING_METHOD = "pop"
ENVIRONMENT = "environ"
ENVIRONMENT_READER = "getenv"
# The calls of a pattern, whose match gives a group by its name and never by a key of an older form.
MATCHING_CALLS = frozenset({"finditer", "fullmatch", "match", "search"})
# What the name of a function holds that takes an object and a key and gives no value of it: it judges the value, or it reads an attribute, which Python itself renames.
NO_KEY_READER = re.compile(r"^_*(?:is|has|getattr|hasattr|isinstance)(?:_|$)|problem|valid|check|error")

ABSENCE_ERRORS = frozenset({"BaseException", "Exception", "KeyError", "LookupError"})
LEAVING = (ast.Break, ast.Continue, ast.Raise, ast.Return)
RETURNED = "return"

LONG_OPTION = "--"
ARGUMENT_CALL = "add_argument"
ALIASES_KEYWORD = "aliases"

FALLBACK_MESSAGE = "reads one value by the key {first} or the key {second} of the same object, and one thing has one name"
MOVE_MESSAGE = "moves a value to the key {first} from the key {second} of the same object, and one thing has one name"
OPTION_MESSAGE = "gives an option or a command of a script a second name"
SCRIPT_MESSAGE = "the scripts {names} are one file, and a script has one name"

# HELPERS ---------------------------------------------------------------- #


def is_other_key(first: KeyRead, second: KeyRead) -> bool:
    """Tell whether two reads take two values of one object, neither of which holds the other."""
    shared = min(len(first.keys), len(second.keys))
    return first.source == second.source and first.keys[:shared] != second.keys[:shared]


def first_pair(reads: Sequence[KeyRead]) -> Optional[Pair]:
    """Give the first two of some reads that take two keys of one object, or None."""
    return next(((first, second) for place, first in enumerate(reads) for second in reads[place + 1 :] if is_other_key(first, second)), None)


def truth_nodes(nodes: Iterable[ast.AST]) -> Set[int]:
    """Give the ids of the expressions that are asked only whether they hold, where two keys are two questions and no fallback."""
    waiting: List[ast.AST] = []
    for node in nodes:
        if isinstance(node, (ast.Assert, ast.If, ast.IfExp, ast.While)):
            waiting.append(node.test)
        elif isinstance(node, ast.comprehension):
            waiting.extend(node.ifs)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            waiting.append(node.operand)
        elif isinstance(node, ast.Call) and last_name(node.func) == "bool":
            waiting.extend(node.args)
        elif isinstance(node, ast.BoolOp) and any(isinstance(value, ast.Compare) or (isinstance(value, ast.UnaryOp) and isinstance(value.op, ast.Not)) for value in node.values):
            waiting.append(node)
        elif isinstance(node, FUNCTION_NODES) and last_name(node.returns) == "bool":
            waiting.extend(part.value for part in ast.walk(node) if isinstance(part, ast.Return) and part.value is not None)
    found: Set[int] = set()
    while waiting:
        node = waiting.pop()
        found.add(id(node))
        waiting.extend(node.values if isinstance(node, ast.BoolOp) else ())
    return found


def place_text(node: Optional[ast.AST]) -> str:
    """Give the text of a name or of an attribute of one, such as `self.wait`, or an empty text for any other node."""
    if isinstance(node, ast.Attribute):
        start = place_text(node.value)
        return f"{start}.{node.attr}" if start else ""
    return node.id if isinstance(node, ast.Name) else ""


def target_names(target: ast.AST) -> List[str]:
    """List the names that the target of a loop binds."""
    return [node.id for node in ast.walk(target) if isinstance(node, ast.Name)]

# CORE - READS ---------------------------------------------------------------- #


class KeyReader:
    """The reading of one scope: which key of which object an expression can give, itself or through a name that holds the value read."""

    def __init__(self, scope: ast.AST, constants: Mapping[str, Any]) -> None:
        self.scope = scope
        self.nodes = [scope, *scope_nodes(scope)]
        self.constants = constants
        self.held: Dict[str, List[KeyRead]] = {}
        self.loop_keys = {name for node in self.nodes if isinstance(node, (ast.For, ast.comprehension)) and self.is_key_list(node.iter) for name in target_names(node.target)}
        self.matches: Set[str] = set()
        self.matches.update(name for node in self.nodes if isinstance(node, (ast.For, ast.comprehension)) and self._is_match(node.iter) for name in target_names(node.target))
        assigning = [node for node in self.nodes if isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr))]
        for node in sorted(assigning, key=lambda node: (node.lineno, node.col_offset)):
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                self._hold(target, node.value)

    @staticmethod
    def _is_match(node: Optional[ast.AST]) -> bool:
        """Tell whether an expression is the match of a pattern."""
        return isinstance(node, ast.Call) and last_name(node.func) in MATCHING_CALLS

    def _hold(self, target: ast.AST, value: Optional[ast.AST]) -> None:
        """Keep what each name of an assignment first stands for."""
        if isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple) and len(target.elts) == len(value.elts):
            for name, part in zip(target.elts, value.elts):
                self._hold(name, part)
        elif place_text(target):
            self.matches.update([place_text(target)] if self._is_match(value) else ())
            reads = self.choices(value)
            if reads:
                self.held.setdefault(place_text(target), reads)

    def key_of(self, node: ast.AST) -> str:
        """Give the key that an expression names, as a text, by a constant, or by the variable of a loop over keys, or an empty text."""
        if isinstance(node, ast.Constant):
            return node.value if isinstance(node.value, str) else ""
        name = last_name(node)
        if name in self.loop_keys:
            return f"<{name}>"
        value = self.constants.get(name, name) if name.isupper() else ""
        return value if isinstance(value, str) else ""

    def is_key_list(self, node: ast.AST) -> bool:
        """Tell whether a loop goes over several keys that the code states, or over pairs of an old and a new one."""
        if isinstance(node, ast.Call) and last_name(node.func) == "items" and isinstance(node.func, ast.Attribute):
            return self._stated_keys(node.func.value, with_mapping=True)
        return self._stated_keys(node, with_mapping=False)

    def _stated_keys(self, node: ast.AST, with_mapping: bool) -> bool:
        """Tell whether an expression states two or more keys, pairs of them, or, when asked, a mapping from one key to another."""
        if isinstance(node, ast.Dict):
            return with_mapping and bool(node.keys) and all(isinstance(part, ast.Constant) and isinstance(part.value, str) for part in (*node.keys, *node.values))
        if isinstance(node, (ast.List, ast.Tuple)):
            pairs = [part for part in node.elts if isinstance(part, (ast.List, ast.Tuple))]
            stated = [key for part in node.elts for key in (part.elts if part in pairs else [part])]
            return len(stated) > 1 and all(isinstance(key, ast.Constant) and isinstance(key.value, str) or last_name(key).isupper() for key in stated)
        value = self.constants.get(last_name(node))
        if isinstance(value, dict):
            return with_mapping and bool(value) and all(isinstance(part, str) for part in (*value, *value.values()))
        stated = [key for part in value for key in (part if isinstance(part, (list, tuple)) else [part])] if isinstance(value, (list, tuple)) else []
        return len(stated) > 1 and all(isinstance(key, str) for key in stated)

    def own_read(self, node: Optional[ast.AST]) -> Optional[KeyRead]:
        """Give the read that an expression itself is: of a key of an object, of a variable of the environment, or by a function that takes the object and the key, or None."""
        if isinstance(node, ast.Subscript):
            return self._read_from(node.value, self.key_of(node.slice))
        if not isinstance(node, ast.Call) or not node.args:
            return None
        name = last_name(node.func)
        if name == ENVIRONMENT_READER:
            key = self.key_of(node.args[0])
            return KeyRead(ENVIRONMENT, (key,)) if key else None
        if name in KEY_METHODS and isinstance(node.func, ast.Attribute):
            return self._read_from(node.func.value, self.key_of(node.args[0]))
        if len(node.args) == 2 and name and not NO_KEY_READER.search(name) and name not in MATCHING_CALLS:
            thing, key = node.args[0], self.key_of(node.args[1])
            if key and isinstance(thing, (ast.Attribute, ast.Name, ast.Subscript)) and not last_name(thing).isupper():
                return KeyRead(f"{name} {ast.dump(thing)}", (key,))
        return None

    def _read_from(self, thing: ast.AST, key: str) -> Optional[KeyRead]:
        """Give the read of a key of an object, which can itself be read by a key, or None without a key or from the match of a pattern."""
        if not key or self._is_match(thing) or place_text(thing) in self.matches:
            return None
        if last_name(thing) == ENVIRONMENT:
            return KeyRead(ENVIRONMENT, (key,))
        outer = self.choices(thing)
        return KeyRead(outer[0].source, (*outer[0].keys, key)) if outer else KeyRead(ast.dump(thing), (key,))

    def choices(self, node: Optional[ast.AST]) -> List[KeyRead]:
        """List the reads whose value an expression can give, in the order in which it tries them."""
        if isinstance(node, (ast.Attribute, ast.Name)):
            return self.held.get(place_text(node), [])
        if isinstance(node, ast.NamedExpr):
            return self.choices(node.value)
        if isinstance(node, ast.BoolOp):
            parts = node.values if isinstance(node.op, ast.Or) else node.values[-1:]
            return [read for part in parts for read in self.choices(part)]
        if isinstance(node, ast.IfExp):
            return [*self.choices(node.body), *self.choices(node.orelse)]
        read = self.own_read(node)
        if read is not None:
            defaults = node.args[1:] if isinstance(node, ast.Call) and last_name(node.func) in (*KEY_METHODS, ENVIRONMENT_READER) else []
            return [read, *(other for default in defaults for other in self.choices(default))]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and len(node.args) == 1:
            return self.choices(node.args[0])
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and not node.args:
            return self.choices(node.func.value)
        return []

    def asked(self, test: ast.AST) -> List[KeyRead]:
        """List the reads of which a condition asks whether the object holds them."""
        if isinstance(test, ast.UnaryOp):
            return self.asked(test.operand)
        if isinstance(test, ast.BoolOp):
            return [read for part in test.values for read in self.asked(part)]
        if isinstance(test, ast.Call) and last_name(test.func) == "isinstance" and test.args:
            return self.choices(test.args[0])
        if isinstance(test, ast.Compare):
            other = test.comparators[0]
            if isinstance(test.ops[0], (ast.In, ast.NotIn)) and not isinstance(other, (ast.List, ast.Set, ast.Tuple)):
                thing = other.func.value if isinstance(other, ast.Call) and last_name(other.func) == "keys" and isinstance(other.func, ast.Attribute) else other
                read = self._read_from(thing, self.key_of(test.left))
                return [read] if read else []
            is_empty = not other.value if isinstance(other, ast.Constant) else isinstance(other, (ast.Dict, ast.List, ast.Set, ast.Tuple))
            return self.choices(test.left) if is_empty else []
        return self.choices(test)

# CORE - STATEMENTS ---------------------------------------------------------------- #


def outcomes(statements: Sequence[ast.stmt], reader: KeyReader) -> List[Outcome]:
    """List what some statements give a value to, those of an `if` among them included, each with a read that gives it: a target, the return, or a call that takes the value."""
    found: List[Outcome] = []
    for node in statements:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            labels = [ast.dump(target) for target in (node.targets if isinstance(node, ast.Assign) else [node.target])]
            found.extend((label, read) for label in labels for read in reader.choices(node.value))
        elif isinstance(node, ast.Return):
            found.extend((RETURNED, read) for read in reader.choices(node.value))
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            found.extend((ast.dump(node.value.func), read) for argument in node.value.args for read in reader.choices(argument))
        elif isinstance(node, ast.If):
            found.extend((*outcomes(node.body, reader), *outcomes(node.orelse, reader)))
    return found


def values_before(statements: Sequence[ast.stmt], reader: KeyReader) -> List[Outcome]:
    """List what the targets of some statements hold before them: the value that a name was first given, and the key that an assignment sets."""
    targets = [target for node in statements if isinstance(node, ast.Assign) for target in node.targets]
    held = [(ast.dump(target), read) for target in targets for read in reader.held.get(place_text(target), [])]
    return held + [(ast.dump(target), read) for target in targets for read in [reader.own_read(target)] if read is not None]


def crossed_pair(first: Sequence[Outcome], second: Sequence[Outcome], asked: Optional[Sequence[KeyRead]] = None) -> Optional[Pair]:
    """Give two reads of two keys of one object that two ways through the code give to the same target, one of them asked about when that counts, or None."""
    return next(
        ((one, other) for target, one in first for label, other in second if target == label and is_other_key(one, other) and (asked is None or one in asked or other in asked)),
        None,
    )


def if_pair(node: ast.If, following: Sequence[ast.stmt], reader: KeyReader) -> Optional[Pair]:
    """Give the two keys between which an `if` chooses by whether the object holds one of them, or None. A move inside it is a problem of its own line."""
    if any(move_pair(part, node.body, reader) for part in node.body):
        return None
    leaves = isinstance(node.body[-1], LEAVING)
    others = outcomes(node.orelse or (following[:1] if leaves else []), reader)
    return crossed_pair(outcomes(node.body, reader), [*others, *values_before(node.body, reader)], reader.asked(node.test))


def try_pair(node: ast.Try, reader: KeyReader) -> Optional[Pair]:
    """Give the key that a `try` reads and the one that it reads where the first is absent, or None."""
    absent = [part for handler in node.handlers if handler.type is None or any(last_name(name) in ABSENCE_ERRORS for name in ast.walk(handler.type)) for part in handler.body]
    return crossed_pair(outcomes(node.body, reader), outcomes(absent, reader))


def move_pair(node: ast.stmt, block: Sequence[ast.stmt], reader: KeyReader) -> Optional[Pair]:
    """Give the key that an assignment sets and the one of the same object whose value it takes away from there, or None."""
    if not isinstance(node, ast.Assign):
        return None
    removed = [reader.own_read(target) for part in block if isinstance(part, ast.Delete) for target in part.targets]
    taken = [read for read in reader.choices(node.value) if (isinstance(node.value, ast.Call) and last_name(node.value.func) == MOVING_METHOD) or read in removed]
    targets = [read for target in node.targets for read in [reader.own_read(target)] if read is not None]
    return next(((target, read) for target in targets for read in taken if is_other_key(target, read)), None)

# CORE - OLDER FORMS ---------------------------------------------------------------- #


def expression_pair(node: ast.AST, reader: KeyReader, truths: Set[int]) -> Optional[Pair]:
    """Give the two keys of one object of which an expression gives the second where the first is absent, or None."""
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or) and id(node) not in truths:
        return first_pair(reader.choices(node))
    if isinstance(node, ast.IfExp):
        first, second = ([("", read) for read in reader.choices(part)] for part in (node.body, node.orelse))
        return crossed_pair(first, second, reader.asked(node.test))
    return first_pair(reader.choices(node)) if isinstance(node, ast.Call) and len(node.args) > 1 and reader.own_read(node) else None


def has_second_name(node: ast.AST) -> bool:
    """Tell whether a call gives an option of a script two long names, or a command of one an alias."""
    if not isinstance(node, ast.Call):
        return False
    names = [part for part in node.args if isinstance(part, ast.Constant) and isinstance(part.value, str) and part.value.startswith(LONG_OPTION)]
    return (last_name(node.func) == ARGUMENT_CALL and len(names) > 1) or any(keyword.arg == ALIASES_KEYWORD and getattr(keyword.value, "elts", None) for keyword in node.keywords)


def blocks_of(reader: KeyReader) -> Iterator[List[ast.stmt]]:
    """Give each run of statements of a scope, those of the functions inside it left out."""
    for node in reader.nodes:
        if node is reader.scope or not isinstance(node, FUNCTION_NODES):
            values = (getattr(node, field, None) for field in BLOCK_FIELDS)
            yield from (value for value in values if isinstance(value, list) and value)


def scope_problems(reader: KeyReader) -> Iterator[Tuple[int, str]]:
    """Give each line of a scope that takes a second name for one thing, with what is wrong."""
    truths = truth_nodes(reader.nodes)
    pairs: List[Tuple[int, str, Optional[Pair]]] = [(node.lineno, FALLBACK_MESSAGE, expression_pair(node, reader, truths)) for node in reader.nodes if isinstance(node, ast.expr)]
    for block in blocks_of(reader):
        for place, node in enumerate(block):
            if isinstance(node, ast.If):
                pairs.append((node.lineno, FALLBACK_MESSAGE, if_pair(node, block[place + 1 :], reader)))
            elif isinstance(node, ast.Try):
                pairs.append((node.lineno, FALLBACK_MESSAGE, try_pair(node, reader)))
            else:
                pairs.append((node.lineno, MOVE_MESSAGE, move_pair(node, block, reader)))
    yield from ((line, message.format(first=".".join(pair[0].keys), second=".".join(pair[1].keys))) for line, message, pair in pairs if pair)
    yield from ((node.lineno, OPTION_MESSAGE) for node in reader.nodes if has_second_name(node))


def script_problems(scripts: Mapping[str, Any]) -> List[str]:
    """List what is wrong with the scripts that a module declares, as paths by their names: each file that two names stand for."""
    names: Dict[str, List[str]] = {}
    for name, place in scripts.items():
        if isinstance(place, str):
            names.setdefault(posixpath.normpath(place), []).append(name)
    return [SCRIPT_MESSAGE.format(names=" and ".join(same)) for same in names.values() if len(same) > 1]


def older_form_findings(files: Sequence[Path], folder: Path, declarations: Mapping[Path, Mapping[str, Any]]) -> List[Finding]:
    """Report each line of the Python files that takes a second name for one thing, one finding for a line, then each script with two names, from the scripts by the file that declares them, with each path relative to the folder."""
    constants = shared_constants(files)
    findings: List[Finding] = []
    for path in files:
        tree = parse_python(path)
        known = {**constants, **named_constants(tree)}
        problems: Dict[int, str] = {}
        for scope in scopes_of(tree):
            for line, problem in scope_problems(KeyReader(scope, known)):
                problems.setdefault(line, problem)
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, path), line, problem) for line, problem in sorted(problems.items()))
    return findings + [Finding(AUDIT_NAME, relative_name(folder, file), 0, problem) for file, scripts in declarations.items() for problem in script_problems(scripts)]
