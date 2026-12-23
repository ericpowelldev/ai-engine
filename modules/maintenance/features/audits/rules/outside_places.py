"""The audit `outside_places`: each place in code that reaches the home folder, names a shell startup file, or writes to a fixed place outside the engine, as a candidate that a person judges."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .findings import Finding, excerpt
from .files import read_lines, relative_name
from .python_code import HOLE, PATH_CALLS, PYTHON_SUFFIX, docstring_nodes, last_name, nodes_of, parse_python
from .python_scopes import assigned_values
from .written_places import HOME_MARK, HOME_VARIABLES, MAX_STEPS, PATH_BUILDERS, call_problems, stated_start

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "outside_places"

# The calls that read an entry by its name, from the environment too.
READ_CALLS = ("get", "getenv", "pop", "setdefault")

# The name of the home folder in code, such as `home`, `HOME_FOLDER`, and `user_home`.
HOME_NAME = re.compile(r"(?:^|_)home(?:_(?:dir|directory|folder|path))?$", re.IGNORECASE)

# The names of the shell startup files without their dot, and a stretch of a name that a value fills in.
STARTUP_NAMES = r"(?:zshrc|zshenv|zprofile|zlogin|bashrc|bash_profile|bash_login|kshrc|cshrc|tcshrc)"
FILLED = r"(?:\{\w*\}|%s|\*|\$\w+|\$\{\w+\})"

# A shell startup file. `.profile` is one in the home folder alone, since a project's own profile has that name too.
STARTUP_FILE_PATTERN = re.compile(
    rf"(?<![\w.])\.{STARTUP_NAMES}(?!\w)|(?:~|\$HOME|\$\{{HOME\}})/\.profile(?![\w/-])|(?<![\w.])\.{FILLED}(?:sh)?(?:rc|_profile|profile)(?!\w)|(?<![\w.-])config\.fish(?!\w)|\w*\.?PowerShell_profile\.ps1"
)
FILLED_PLACE = re.compile(r"%s|\{\}")
DOTLESS_STARTUP_NAME = re.compile(STARTUP_NAMES)

# A text of several words names a startup file to a person, unless it is a command that a shell runs on the file.
SHELL_COMMAND = re.compile(r"^\s*(?:\.|cat|cp|echo|grep|ln|mv|printf|rm|sed|source|tee|touch)\s|>")

# The calls that show a text to a person, and those of a stream that do.
SHOWING_CALLS = frozenset({"print", "critical", "debug", "error", "exception", "info", "warning", "warn", "add_argument", "ArgumentParser"})
STREAMS = ("stderr", "stdout")
SHOWN_LINE = re.compile(r"\s*(?:echo|printf)\b[^|>;&]*(?:>\s?&2\s*)?$")
QUOTED = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'[^']*'")

# A `~` before a space and more text is the match operator of awk, and one after `^` or beside another `~` is matched as text: neither is the home folder.
SHELL_HOME_PATTERN = re.compile(r"(?<![\w/.!^~])~(?=/\S|[\"']|/?\s*(?:$|[;&|)<>#]))|\$\{?(?:HOME|USERPROFILE)\b")
SHELL_WRITE_PATTERN = re.compile(r">\s*[\"']?(/(?!dev/)[\w./-]+)")
# A tag of markup, whose closing `>` redirects nothing.
MARKUP_TAG = re.compile(r"</?[A-Za-z][\w:.-]*(?:\s+[\w:.-]+=(?:\"[^\"]*\"|'[^']*'))*/?>")
COMMENT_START = "#"

# HELPERS ---------------------------------------------------------------- #


def is_home(node: Optional[ast.AST], assigned: Dict[str, ast.AST], depth: int = 0) -> bool:
    """Tell whether an expression is the home folder: by its name, by the call or the variable that gives it, or as a path built from that alone."""
    if node is None or depth > MAX_STEPS:
        return False
    if isinstance(node, (ast.Attribute, ast.Name)):
        return HOME_NAME.search(last_name(node)) is not None or (isinstance(node, ast.Name) and is_home(assigned.get(node.id), assigned, depth + 1))
    if isinstance(node, ast.Call) and HOME_NAME.search(last_name(node.func)):
        return True
    if isinstance(node, ast.Call) and last_name(node.func) in PATH_BUILDERS and len(node.args) < 2:
        built_from = node.args[0] if node.args else node.func.value if isinstance(node.func, ast.Attribute) else None
        return stated_start(built_from, assigned) == HOME_MARK or is_home(built_from, assigned, depth + 1)
    return bool(reads_variable(node))


def filled_text(node: ast.AST) -> Tuple[str, List[ast.AST]]:
    """Give the text whose places an expression fills in by `%` or by `format`, with the values in their order, or an empty text."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
        text, values = node.left, list(node.right.elts) if isinstance(node.right, ast.Tuple) else [node.right]
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        text, values = node.func.value, list(node.args)
    else:
        return "", []
    return (text.value, values) if isinstance(text, ast.Constant) and isinstance(text.value, str) else ("", [])


def joined_text(node: ast.AST, assigned: Dict[str, ast.AST], depth: int = 0) -> str:
    """Give the text or the path that an expression puts together, with the home folder as its mark, and each value that the file does not state, or that names a startup file where it is stated, as a hole."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else HOLE
    if depth > MAX_STEPS:
        return HOLE
    if isinstance(node, ast.FormattedValue):
        return joined_text(node.value, assigned, depth + 1)
    if isinstance(node, ast.JoinedStr):
        return "".join(joined_text(piece, assigned, depth + 1) for piece in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Div)):
        return ("/" if isinstance(node.op, ast.Div) else "").join(joined_text(side, assigned, depth + 1) for side in (node.left, node.right))
    filled, values = filled_text(node)
    if filled:
        return FILLED_PLACE.sub(lambda place: joined_text(values.pop(0), assigned, depth + 1) if values else place.group(0), filled)
    if isinstance(node, ast.Call) and last_name(node.func) in PATH_CALLS and len(node.args) > (last_name(node.func) != "joinpath"):
        parts = [node.func.value, *node.args] if last_name(node.func) == "joinpath" and isinstance(node.func, ast.Attribute) else node.args
        return "/".join(joined_text(part, assigned, depth + 1) for part in parts)
    if is_home(node, assigned):
        return HOME_MARK
    stated = joined_text(assigned[node.id], assigned, depth + 1) if isinstance(node, ast.Name) and node.id in assigned else HOLE
    return HOLE if STARTUP_FILE_PATTERN.search(stated) else stated


def shown_nodes(tree: ast.AST, assigned: Dict[str, ast.AST]) -> Set[int]:
    """Give the ids of the nodes that only make a text for a person: what a call shows, what an error says, and the value of a name that is used in nothing else."""
    shown: Set[int] = set()
    for node in nodes_of(tree):
        streamed = isinstance(node, ast.Call) and last_name(node.func) == "write" and isinstance(node.func, ast.Attribute) and last_name(node.func.value) in STREAMS
        if streamed or isinstance(node, ast.Raise) or (isinstance(node, ast.Call) and last_name(node.func) in SHOWING_CALLS):
            texts = node.args if isinstance(node, ast.Call) else [node]
            shown.update(id(part) for text in texts for part in ast.walk(text))
    uses: Dict[str, List[int]] = {}
    for node in nodes_of(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            uses.setdefault(node.id, []).append(id(node))
    waiting = {name for name in assigned if name in uses}
    only_shown = {name for name in waiting if shown.issuperset(uses[name])}
    while only_shown:
        shown.update(id(part) for name in only_shown for part in ast.walk(assigned[name]))
        waiting -= only_shown
        only_shown = {name for name in waiting if shown.issuperset(uses[name])}
    return shown


def startup_files_in(text: str) -> List[str]:
    """List the shell startup files that a text names as a path or in a command, and not those it speaks of."""
    if " " in text.strip() and not SHELL_COMMAND.search(text):
        return []
    whole = [text] if DOTLESS_STARTUP_NAME.fullmatch(text) else []
    return whole or list(dict.fromkeys(STARTUP_FILE_PATTERN.findall(text)))


def startup_places(tree: ast.AST, assigned: Dict[str, ast.AST], skipped: Set[int]) -> List[Tuple[int, str]]:
    """List the line and the description of each expression that names a shell startup file, whole or put together from pieces, each once in its largest expression."""
    covered = {*skipped, *shown_nodes(tree, assigned)}
    found: List[Tuple[int, str]] = []
    for node in nodes_of(tree):
        if id(node) in covered or not isinstance(node, (ast.BinOp, ast.Call, ast.Constant, ast.JoinedStr)):
            continue
        names = startup_files_in(joined_text(node, assigned))
        if names:
            covered.update(map(id, ast.walk(node)))
            found.extend((node.lineno, f"names the shell startup file {name}") for name in names)
    return found


def reads_variable(node: ast.AST) -> str:
    """Give the variable of the home folder that a node reads by its name, or keeps the name of, or an empty text."""
    read: Optional[ast.AST] = None
    if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load):
        read = node.slice.value if type(node.slice).__name__ == "Index" else node.slice
    elif isinstance(node, ast.Call) and last_name(node.func) in READ_CALLS and node.args:
        read = node.args[0]
    elif isinstance(node, ast.Assign):
        read = node.value
    return read.value if isinstance(read, ast.Constant) and read.value in HOME_VARIABLES else ""


def python_places(path: Path) -> List[Tuple[int, str]]:
    """List the line and the description of each place that a Python file reaches outside the engine."""
    tree = parse_python(path)
    skipped, assigned = docstring_nodes(tree), assigned_values(tree)
    found: List[Tuple[int, str]] = []
    for node in nodes_of(tree):
        variable = reads_variable(node)
        if variable:
            found.append((node.lineno, f"names the variable {variable} of the home folder"))
        if isinstance(node, ast.Call):
            found.extend((node.lineno, problem) for problem in call_problems(node, assigned))
    return sorted({*found, *startup_places(tree, assigned, skipped)})


def shell_places(lines: Sequence[str]) -> List[Tuple[int, str]]:
    """List the line and the description of each place that a shell script reaches outside the engine, its comments and the lines that only print left out."""
    found: List[Tuple[int, str]] = []
    for number, line in enumerate(lines, start=1):
        only_prints = SHOWN_LINE.match(QUOTED.sub("", line)) and "$(" not in line
        if line.lstrip().startswith(COMMENT_START) or only_prints:
            continue
        found.extend((number, f"names the home folder as {name}") for name in dict.fromkeys(SHELL_HOME_PATTERN.findall(line)))
        found.extend((number, f"names the shell startup file {name}") for name in dict.fromkeys(STARTUP_FILE_PATTERN.findall(line)))
        found.extend((number, f"writes to {place}, a fixed place outside the engine") for place in dict.fromkeys(SHELL_WRITE_PATTERN.findall(MARKUP_TAG.sub(" ", line))))
    return found

# CORE - OUTSIDE PLACES ---------------------------------------------------------------- #


def outside_place_findings(files: Sequence[Path], folder: Path) -> List[Finding]:
    """Report each place in the code files that reaches the home folder, a shell startup file, or a fixed place outside the engine, with what it reaches, and each path relative to the folder."""
    findings: List[Finding] = []
    for path in map(Path, files):
        lines = read_lines(path)
        places = python_places(path) if path.suffix == PYTHON_SUFFIX else shell_places(lines)
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, path), number, f"the code {problem}, in the line \"{excerpt(lines[number - 1].strip())}\"") for number, problem in places)
    return findings
