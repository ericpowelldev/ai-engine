"""The audit `weak_tests`: each test that asserts nothing, itself or through a helper of its file, of a base class, or of another file of tests, each whose every assertion holds whatever the code does, and each assertion that compares a value with itself."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import copy
import re
import unittest
from dataclasses import dataclass, field
from pathlib import Path
from typing import Container, Dict, Iterator, List, Optional, Sequence, Set, Tuple

from .findings import Finding, excerpt
from .files import TESTS_FOLDER, TEST_FILE_PREFIX, read_lines, relative_name
from .python_code import FUNCTION_NODES, OWN_OBJECTS, PYTHON_SUFFIX, assigned_expressions, imported_files, imports_of, last_name, loaded_path_pieces, nodes_of, parse_python

# TYPES ---------------------------------------------------------------- #


@dataclass
class TestCode:
    """What a file of tests defines and brings in: its functions and classes by name, and for each name it brings in, the file and the name there, with no name for a whole file."""

    functions: Dict[str, ast.AST] = field(default_factory=dict)
    classes: Dict[str, ast.ClassDef] = field(default_factory=dict)
    brought: Dict[str, Tuple[Path, str]] = field(default_factory=dict)


# A function or a class, with the file that defines it.
Definition = Tuple[Path, ast.AST]

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "weak_tests"
TEST_PREFIX = "test"
TEST_CLASS_WORD = "Test"

# The name of an assertion, of unittest or a helper, such as `assertEqual` and `assert_called_once`, and not of a value such as `assertions`.
ASSERTION_NAME = re.compile(r"^assert(?:_|[A-Z])")
FAIL_NAME = "fail"
ASSERTION_ERRORS = ("AssertionError", "failureException")
SUPER_NAME = "super"
CLEARING_METHOD = "tearDown"
HASH_CALL = "hash"

# The assertions of unittest that hold for any value compared with itself.
SAMENESS_ASSERTIONS = frozenset(
    {"assertAlmostEqual", "assertCountEqual", "assertDictEqual", "assertEqual", "assertGreaterEqual", "assertIs", "assertLessEqual", "assertListEqual", "assertMultiLineEqual", "assertSequenceEqual", "assertSetEqual", "assertTupleEqual"}
)
IDENTITY_ASSERTION = "assertIs"
MEMBER_ASSERTION = "assertIn"
LENGTH_ASSERTION = "assertGreaterEqual"
FALSE_ASSERTION = "assertFalse"
TRUTH_ASSERTIONS = frozenset({FALSE_ASSERTION, "assertTrue"})
ONE_VALUE_ASSERTIONS = TRUTH_ASSERTIONS | {"assertIsNone", "assertIsNotNone"}
SAMENESS_OPERATORS = (ast.Eq, ast.GtE, ast.Is, ast.LtE)
DIFFERENCE_OPERATORS = (ast.Gt, ast.IsNot, ast.Lt, ast.NotEq)
IDENTITY_OPERATORS = (ast.Is, ast.IsNot)

# The names by which the assertions of unittest take the values they judge, those of a first value before those of a second.
VALUE_KEYWORDS = ("expr", "first", "member", "list1", "seq1", "d1", "second", "container", "list2", "seq2", "d2")

# The calls that give another value each time by what they are for: the next piece of a source, the time, and chance.
CHANGING_CALL = re.compile(
    r"^(?:next|anext|input|pop|popitem|popleft|get_nowait|recv|read|read1|readline|readlines|tell|time|time_ns|monotonic|monotonic_ns|perf_counter|perf_counter_ns|now|utcnow|today"
    r"|rand\w*|choices?|sample|shuffle|uniform|getrandbits|uuid[14]|token_\w+|urandom|mkdtemp|mkstemp)$"
)

NO_ASSERTION_MESSAGE = "the test {name} asserts nothing"
SURE_ASSERTIONS_MESSAGE = "each assertion of the test {name} holds whatever the code does"
SAME_VALUE_MESSAGE = "the assertion compares a value with itself, in the line \"{line}\""

# HELPERS ---------------------------------------------------------------- #


def is_literal(node: ast.AST) -> bool:
    """Tell whether an expression is a value that no code can change."""
    try:
        ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError):
        return False
    return True


def has_call(node: ast.AST) -> bool:
    """Tell whether an expression calls anything."""
    return any(isinstance(part, (ast.Await, ast.Call)) for part in ast.walk(node))


def is_new_object(node: ast.AST) -> bool:
    """Tell whether an expression makes an object of a class, by the capital that a class's name starts with, or gives the hash of one."""
    if not isinstance(node, ast.Call):
        return False
    name = last_name(node.func)
    return (name == HASH_CALL and any(map(is_new_object, node.args))) or name.lstrip("_")[:1].isupper()


def can_differ(node: ast.AST, by_identity: bool) -> bool:
    """Tell whether an expression can give two values where it stands twice: a call compared by identity, which proves that its value is kept, a new object, whose class says what is equal, and a call that gives another value each time."""
    changing = any(isinstance(part, ast.Call) and CHANGING_CALL.match(last_name(part.func)) for part in ast.walk(node))
    return changing or is_new_object(node) or (by_identity and has_call(node))


def compares_with_itself(node: ast.AST, is_negated: bool = False) -> bool:
    """Tell whether a condition says that a value, or what a call gives, is the same as itself or is in a list that states it, or with a `not`, that it does not differ from itself."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return compares_with_itself(node.operand, not is_negated)
    if not isinstance(node, ast.Compare) or len(node.ops) != 1:
        return False
    left, operation, right = node.left, node.ops[0], node.comparators[0]
    if isinstance(operation, ast.In) and not is_negated and isinstance(right, (ast.List, ast.Set, ast.Tuple)):
        return any(compares_with_itself(ast.Compare(left, [ast.Eq()], [member])) for member in right.elts)
    says_the_same = isinstance(operation, DIFFERENCE_OPERATORS if is_negated else SAMENESS_OPERATORS)
    return says_the_same and ast.dump(left) == ast.dump(right) and not can_differ(left, isinstance(operation, IDENTITY_OPERATORS))


def is_settled(node: ast.AST) -> bool:
    """Tell whether a condition has one outcome whatever the code does: a literal, a tuple with a member, a value compared with itself, a length of at least zero, or either of these after an `or`."""
    if compares_with_itself(node):
        return True
    if isinstance(node, ast.BoolOp):
        return isinstance(node.op, ast.Or) and any(isinstance(value, ast.Constant) and value.value for value in node.values)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return is_settled(node.operand) and not compares_with_itself(node.operand)
    if isinstance(node, ast.Tuple):
        return bool(node.elts)
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        left, operation, right = node.left, node.ops[0], node.comparators[0]
        is_length = isinstance(left, ast.Call) and last_name(left.func) == "len" and isinstance(right, ast.Constant) and right.value == 0
        return (isinstance(operation, ast.GtE) and is_length) or (is_literal(left) and is_literal(right))
    return is_literal(node)


def values_of(assertion: ast.Call) -> List[ast.AST]:
    """List the values that a call of an assertion of unittest judges, by their place and by their name."""
    return [*assertion.args, *(keyword.value for name in VALUE_KEYWORDS for keyword in assertion.keywords if keyword.arg == name)]


def condition_of(assertion: ast.AST) -> Optional[ast.AST]:
    """Give what an `assert`, or an assertion of unittest that judges one truth, two values for sameness, or a member of a list, says of its values, as one condition, or None."""
    if isinstance(assertion, ast.Assert):
        return assertion.test
    name, values = (last_name(assertion.func), values_of(assertion)) if isinstance(assertion, ast.Call) else ("", [])
    if name in TRUTH_ASSERTIONS and values:
        return ast.UnaryOp(ast.Not(), values[0]) if name == FALSE_ASSERTION else values[0]
    if name in SAMENESS_ASSERTIONS | {MEMBER_ASSERTION} and len(values) > 1:
        operation = {IDENTITY_ASSERTION: ast.Is(), LENGTH_ASSERTION: ast.GtE(), MEMBER_ASSERTION: ast.In()}.get(name, ast.Eq())
        return ast.Compare(values[0], [operation], [values[1]])
    return None


def is_sure(assertion: ast.AST) -> bool:
    """Tell whether an `assert` or a call of an assertion of unittest has one outcome whatever the code does."""
    condition = condition_of(assertion)
    if condition is not None:
        return is_settled(condition)
    name = last_name(assertion.func)
    compared = assertion.args[: 1 if name in ONE_VALUE_ASSERTIONS else 2]
    return hasattr(unittest.TestCase, name) and ASSERTION_NAME.match(name) is not None and bool(compared) and all(map(is_literal, compared))

# CORE - REPEATED CALLS ---------------------------------------------------------------- #


def held_name(node: ast.AST) -> str:
    """Give the name that a value is kept under: a name, or one of the test case itself such as `self.expected`, or an empty text."""
    if isinstance(node, ast.Attribute):
        return f"{node.value.id}.{node.attr}" if isinstance(node.value, ast.Name) and node.value.id in OWN_OBJECTS else ""
    return last_name(node)


class HeldCalls(ast.NodeTransformer):
    """Puts the call in place of each name that holds what it gave."""

    def __init__(self, held: Dict[str, ast.AST]) -> None:
        self.held = held

    def visit(self, node: ast.AST) -> ast.AST:
        """Give the call that a name holds, or the node with the names inside it replaced."""
        return self.held.get(held_name(node)) or self.generic_visit(node)


def kept_calls(assignment: ast.Assign) -> Dict[str, ast.AST]:
    """Give the call that each name of an assignment holds, also where one assigns several values to several names."""
    pairs = [(target, assignment.value) for target in assignment.targets]
    for target, value in list(pairs):
        if isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple) and len(target.elts) == len(value.elts):
            pairs.extend(zip(target.elts, value.elts))
    return {held_name(target): value for target, value in pairs if held_name(target) and has_call(value)}


def assertion_in(statement: ast.stmt) -> Optional[ast.AST]:
    """Give the assertion that a statement is: an `assert`, or a call of an assertion of unittest, or None."""
    if isinstance(statement, ast.Assert):
        return statement
    called = statement.value if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call) else None
    return called if called is not None and condition_of(called) is not None else None


def same_comparisons(tree: ast.AST) -> Dict[int, int]:
    """Find the id and the line of each assertion that compares a value with itself. A name counts as the call it holds, as long as nothing else was called between."""
    found: Dict[int, int] = {}
    blocks = [block for node in ast.walk(tree) for block in (getattr(node, name, None) for name in ("body", "orelse", "finalbody")) if isinstance(block, list)]
    for block in blocks:
        held: Dict[str, ast.AST] = {}
        for statement in block:
            assertion = assertion_in(statement)
            if assertion is not None:
                judged = [assertion, HeldCalls(held).visit(copy.deepcopy(assertion))] if held else [assertion]
                if any(compares_with_itself(condition_of(form)) for form in judged):
                    found[id(assertion)] = statement.lineno
                elif has_call(condition_of(assertion)):
                    held = {}
            elif isinstance(statement, ast.Assign) and has_call(statement.value):
                kept = {**held, **kept_calls(statement)}
                held = {name: call for name, call in kept.items() if name in kept_calls(statement) or ast.dump(call) == ast.dump(statement.value)}
            else:
                held = {}
    return found

# CORE - TEST FILES ---------------------------------------------------------------- #


class TestFiles:
    """The files of tests that an audit looks into, each read once, and the search for a name in them."""

    def __init__(self, engine_root: Path) -> None:
        self.engine_root = engine_root
        self.read: Dict[Path, TestCode] = {}

    def code_of(self, path: Path) -> TestCode:
        """Read what a file defines and brings in."""
        if path not in self.read:
            tree = parse_python(path)
            code = self.read[path] = TestCode()
            code.functions = {node.name: node for node in tree.body if isinstance(node, FUNCTION_NODES)}
            code.classes = {node.name: node for node in nodes_of(tree) if isinstance(node, ast.ClassDef)}
            code.brought = {**self._imported(tree, path), **self._loaded(tree, path)}
        return self.read[path]

    def _imported(self, tree: ast.Module, path: Path) -> Dict[str, Tuple[Path, str]]:
        """Give what each name that an import binds stands for, where it is a file of a tests folder or something in one."""
        renamed = {(node.lineno, alias.name): alias.asname or alias.name for node in nodes_of(tree) if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names}
        found: Dict[str, Tuple[Path, str]] = {}
        for name in imports_of(tree):
            reached = {member: file for member, file in imported_files(name, path, [self.engine_root, path.parent]).items() if TESTS_FOLDER in file.parts}
            for member in name.members:
                if member in reached or "" in reached:
                    found[renamed[(name.line, member)]] = (reached[member], "") if member in reached else (reached[""], member)
            whole_name = renamed.get((name.line, ".".join(name.parts)), "")
            if not name.members and "" in reached and whole_name:
                found[whole_name] = (reached[""], "")
        return found

    @staticmethod
    def _loaded(tree: ast.Module, path: Path) -> Dict[str, Tuple[Path, str]]:
        """Give the file that each name holds which a loader of files gives, found in the folder of tests by the folders and the file that its path states."""
        tests = next((folder for folder in path.parents if folder.name == TESTS_FOLDER), None)
        assigned = assigned_expressions(tree)
        found: Dict[str, Tuple[Path, str]] = {}
        for name, expression in assigned.items():
            texts = [piece.value for piece in loaded_path_pieces(expression, assigned) if isinstance(piece, ast.Constant) and isinstance(piece.value, str)]
            stated = Path(*texts[: next((number for number, text in enumerate(texts, start=1) if text.endswith(PYTHON_SUFFIX)), 0)])
            for file in sorted(tests.rglob(stated.name)) if tests is not None and stated.name else []:
                if file.parts[-len(stated.parts) :] == stated.parts:
                    found[name] = (file, "")
        return found

    def definition(self, path: Path, name: str, seen: Tuple = ()) -> Optional[Definition]:
        """Find the function or the class that a name of a file stands for, there or in the file it comes from, or None."""
        code = self.code_of(path)
        node = code.functions.get(name) or code.classes.get(name)
        if node is not None:
            return path, node
        origin = code.brought.get(name)
        return self.definition(*origin, (*seen, (path, name))) if origin and origin[1] and origin not in seen else None

    def definition_of(self, path: Path, node: ast.AST) -> Optional[Definition]:
        """Find what a name, or a name of a file brought in such as `kit.check`, stands for, or None."""
        if isinstance(node, ast.Name):
            return self.definition(path, node.id)
        origin = self.code_of(path).brought.get(node.value.id) if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) else None
        return self.definition(origin[0], node.attr) if origin and not origin[1] else None

    def lineage(self, path: Path, node: ast.ClassDef) -> Iterator[Definition]:
        """Give a class and the classes it builds on that can be found, the nearest first."""
        waiting: List[Definition] = [(path, node)]
        seen: Set[int] = set()
        while waiting:
            place, current = waiting.pop(0)
            if id(current) not in seen and isinstance(current, ast.ClassDef):
                seen.add(id(current))
                yield place, current
                waiting.extend(found for found in (self.definition_of(place, base) for base in current.bases) if found)

    def method(self, holder: Optional[Definition], name: str, skipped: Container[int] = ()) -> Optional[Definition]:
        """Find the method of a class, its own or that of a class it builds on, or None, skipping the methods whose ids are given."""
        for path, node in self.lineage(*holder) if holder else ():
            for member in node.body:
                if isinstance(member, FUNCTION_NODES) and member.name == name and id(member) not in skipped:
                    return path, member
        return None

# CORE - ASSERTIONS ---------------------------------------------------------------- #


def is_own_object(node: ast.AST) -> bool:
    """Tell whether an expression is the test case itself: `self`, `cls`, or `super()`."""
    return last_name(node) in OWN_OBJECTS or (isinstance(node, ast.Call) and last_name(node.func) == SUPER_NAME)


def assertions_of(files: TestFiles, function: Definition, holder: Optional[Definition], seen: Set[int]) -> Iterator[bool]:
    """Give, for each assertion that a function makes, itself or through what it uses, whether it can fail."""
    path, node = function
    if id(node) in seen:
        return
    seen.add(id(node))
    same = same_comparisons(node)
    sure_calls = {id(call.func) for call in ast.walk(node) if isinstance(call, ast.Call) and (id(call) in same or is_sure(call))}
    for part in ast.walk(node):
        if isinstance(part, ast.Assert):
            yield id(part) not in same and not is_sure(part)
        elif isinstance(part, ast.Raise) and last_name(part.exc.func if isinstance(part.exc, ast.Call) else part.exc) in ASSERTION_ERRORS:
            yield True
        elif isinstance(part, (ast.Attribute, ast.Name)):
            is_own = isinstance(part, ast.Attribute) and is_own_object(part.value)
            helper = files.method(holder, part.attr, seen if isinstance(part.value, ast.Call) else ()) if is_own else files.definition_of(path, part)
            if helper is not None and isinstance(helper[1], FUNCTION_NODES):
                yield from assertions_of(files, helper, holder, seen)
            elif ASSERTION_NAME.match(last_name(part)) or (is_own and part.attr == FAIL_NAME):
                yield id(part) not in sure_calls

# CORE - WEAK TESTS ---------------------------------------------------------------- #


def tests_in(files: TestFiles, path: Path) -> List[Tuple[ast.AST, Optional[Definition]]]:
    """List the tests of a file, each with the class that holds it: the test methods of its test classes, and in a test file of a tests folder with no such class, its test functions."""
    code = files.code_of(path)
    built_on = {last_name(base) for node in code.classes.values() for base in node.bases}
    test_classes = [node for name, node in code.classes.items() if node.bases or TEST_CLASS_WORD in name or name in built_on]
    methods = [(member, (path, node)) for node in test_classes for member in node.body if isinstance(member, FUNCTION_NODES) and member.name.startswith(TEST_PREFIX)]
    if test_classes or TESTS_FOLDER not in path.parts or not path.name.startswith(TEST_FILE_PREFIX):
        return methods
    return [(node, None) for name, node in code.functions.items() if name.startswith(TEST_FILE_PREFIX)]


def weakness_of(files: TestFiles, path: Path, test: ast.AST, holder: Optional[Definition]) -> Optional[str]:
    """Return why a test cannot fail by what it asserts, or None. What the class asserts after each test counts for the test."""
    seen: Set[int] = set()
    clearing = files.method(holder, CLEARING_METHOD)
    can_fail = [outcome for function in ((path, test), clearing) if function for outcome in assertions_of(files, function, holder, seen)]
    if any(can_fail):
        return None
    return (SURE_ASSERTIONS_MESSAGE if can_fail else NO_ASSERTION_MESSAGE).format(name=test.name)


def same_comparison_findings(path: Path, label: str, reported: Sequence[ast.AST]) -> List[Finding]:
    """Report each assertion of a file that compares a value with itself, outside the tests that are reported as a whole."""
    skipped = {id(part) for test in reported for part in ast.walk(test)}
    lines = [line for assertion, line in same_comparisons(parse_python(path)).items() if assertion not in skipped]
    return [Finding(AUDIT_NAME, label, line, SAME_VALUE_MESSAGE.format(line=excerpt(read_lines(path)[line - 1].strip()))) for line in lines]


def weak_test_findings(files: Sequence[Path], folder: Path, engine_root: Path) -> List[Finding]:
    """Report each test in the Python files of tests, those in a tests folder and those named as a test file, that asserts nothing or nothing that can fail, and each other assertion there that compares a value with itself, with each path relative to the folder."""
    test_files = TestFiles(Path(engine_root))
    findings: List[Finding] = []
    for path in map(Path, files):
        if TESTS_FOLDER not in path.relative_to(folder).parts and not path.name.startswith(TEST_FILE_PREFIX):
            continue
        label = relative_name(folder, path)
        weak = [(test, weakness) for test, weakness in ((test, weakness_of(test_files, path, test, holder)) for test, holder in tests_in(test_files, path)) if weakness]
        findings.extend(Finding(AUDIT_NAME, label, test.lineno, weakness) for test, weakness in weak)
        findings.extend(same_comparison_findings(path, label, [test for test, _weakness in weak]))
    return findings
