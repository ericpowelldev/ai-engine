"""The audit `real_places`: each place where a test touches something real: the home folder, a fixed place, the engine's own folder by a write, the network, or a program of an agent."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Collection, Dict, Iterator, List, Optional, Sequence, Set, Tuple

from .findings import Finding
from .files import TESTS_FOLDER, relative_name
from .python_code import PATH_CALLS, last_name, nodes_of, parse_python
from .python_scopes import imported_names
from .size_caps import scopes_with_values
from .written_places import HOME_VARIABLES, MAX_STEPS, PATH_BUILDERS, call_problems, is_root, own_place, written_paths

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "real_places"

# The packages whose use opens a connection, and the parts of them that open none.
NETWORK_PACKAGES = frozenset({"aiohttp", "ftplib", "http", "httpx", "imaplib", "poplib", "requests", "smtplib", "socket", "telnetlib", "urllib", "urllib3", "webbrowser", "websocket", "xmlrpc"})
CLOSED_PARTS = re.compile(r"^(?:http\.(?:HTTPStatus|cookies|server)|urllib\.(?:error|parse|robotparser|request\.(?:pathname2url|url2pathname|Request))|xmlrpc\.server|socket\.(?:[a-z_]*error|gethostname|getfqdn|timeout|AF_\w+|SOCK_\w+))")
SERVERS = re.compile(r"^(?:http\.server|socketserver|xmlrpc\.server)")
OWN_MACHINE = re.compile(r"localhost|127\.0\.0\.1|^file:|^data:|\[::1\]")

# The programs that a call starts for the network, some of them only with one of these words after them.
NETWORK_PROGRAMS = frozenset({"curl", "ftp", "gh", "nc", "ping", "scp", "sftp", "ssh", "telnet", "wget"})
NETWORK_WORDS = {"git": {"clone", "fetch", "ls-remote", "pull", "push"}, "npm": {"ci", "install", "publish", "view"}, "pip": {"download", "install"}, "pip3": {"download", "install"}, "npx": set(), "uvx": set()}
NETWORK_ADDRESS = re.compile(r"^(?:https?|ssh|git|ftp)://|^git@")
START_CALLS = frozenset({"Popen", "call", "check_call", "check_output", "create_subprocess_exec", "create_subprocess_shell", "popen", "run", "system"})
START_PACKAGES = ("asyncio", "os", "subprocess")
LOOKUP_CALL = "which"
# What gives a started program a place or an environment of the test's own, where another program can stand in for it.
OWN_ENVIRONMENT = "env"
OWN_PATH = "path"

PATCH_CALLS = frozenset({"dict", "object", "patch", "setattr", "setenv"})
COPYING = frozenset({"copy", "copy2", "copyfile", "copytree", "symlink"})
MESSAGE = "a test {problem}, and a test keeps to its own temporary folders, a fake agent, and no network"

# HELPERS ---------------------------------------------------------------- #


def patched_names(tree: ast.Module) -> Set[str]:
    """Give each name that a file swaps for one of its own: the last part of the text by which a call patches it, a variable of the environment that it sets, and an attribute that it assigns."""
    found: Set[str] = set()
    for node in nodes_of(tree):
        if isinstance(node, ast.Call) and last_name(node.func) in PATCH_CALLS:
            texts = [part.value for value in (*node.args, *(keyword.value for keyword in node.keywords)) for part in ast.walk(value) if isinstance(part, ast.Constant) and isinstance(part.value, str)]
            found.update(text.rpartition(".")[2] for text in texts)
            found.update(keyword.arg for keyword in node.keywords if keyword.arg)
        for target in node.targets if isinstance(node, ast.Assign) else ():
            key = target.slice if isinstance(target, ast.Subscript) else None
            found.update([key.value] if isinstance(key, ast.Constant) and isinstance(key.value, str) and last_name(target.value) == "environ" else [])
    return found


def full_name(node: ast.AST, imports: Dict[str, str]) -> str:
    """Give the full name of what a name or an attribute stands for by the imports of its file, or an empty text."""
    parts: List[str] = []
    while isinstance(node, ast.Attribute):
        parts.insert(0, node.attr)
        node = node.value
    return ".".join([imports[node.id], *parts]) if isinstance(node, ast.Name) and node.id in imports else ""


def started_words(call: ast.Call, assigned: Dict[str, ast.AST]) -> List[str]:
    """List the words of the command that a call starts, as far as the file states them, with an empty text for each word it does not."""
    command = call.args[0] if call.args else None
    command = assigned.get(command.id) if isinstance(command, ast.Name) else command
    if isinstance(command, ast.Constant) and isinstance(command.value, str):
        return command.value.split()
    words = command.elts if isinstance(command, (ast.List, ast.Tuple)) else call.args
    return [word.value if isinstance(word, ast.Constant) and isinstance(word.value, str) else "" for word in words]


def base_of(node: Optional[ast.AST], assigned: Dict[str, ast.AST]) -> Optional[ast.AST]:
    """Give the expression that a path is built on: what its first name stands for, through the joins and the calls around it."""
    for _step in range(MAX_STEPS):
        if isinstance(node, ast.Name) and node.id in assigned:
            node = assigned[node.id]
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            node = node.left
        elif isinstance(node, ast.Call) and last_name(node.func) in (*PATH_BUILDERS, *PATH_CALLS):
            node = node.func.value if last_name(node.func) in ("joinpath", "resolve") and isinstance(node.func, ast.Attribute) else node.args[0] if node.args else None
        else:
            break
    return node


# CORE - TOUCHES ---------------------------------------------------------------- #


def network_problems(call: ast.Call, imports: Dict[str, str], patched: Set[str], serves: bool) -> Iterator[str]:
    """Say what of the network a call reaches: one of a package that opens a connection, except to the machine itself or to a server that the test starts."""
    name = full_name(call.func, imports)
    is_open = name.split(".")[0] in NETWORK_PACKAGES and not CLOSED_PARTS.match(name)
    is_own = serves or any(isinstance(part, ast.Constant) and OWN_MACHINE.search(str(part.value)) for part in ast.walk(call))
    if is_open and not is_own and not patched & set(name.split(".")):
        yield f"reaches the network by {name}"


def program_problems(call: ast.Call, imports: Dict[str, str], patched: Set[str], agents: Collection[str], assigned: Dict[str, ast.AST]) -> Iterator[str]:
    """Say which real program a call starts or looks for: one of an agent, or one that reaches the network. One with an environment or a path of the test's own can be a fake."""
    name, given = last_name(call.func), {keyword.arg for keyword in call.keywords}
    if name in patched or "PATH" in patched:
        return
    if name == LOOKUP_CALL and OWN_PATH not in given and len(call.args) == 1:
        text = call.args[0].value if isinstance(call.args[0], ast.Constant) else ""
        if text in agents:
            yield f"looks for the real program {text}"
    if name not in START_CALLS or full_name(call.func, imports).split(".")[0] not in START_PACKAGES or OWN_ENVIRONMENT in given:
        return
    words = started_words(call, assigned)
    program = Path(words[0]).name if words else ""
    if program in agents:
        yield f"starts the real program {program}"
    needed = NETWORK_WORDS.get(program)
    has_address = not needed or program != "git" or any(NETWORK_ADDRESS.search(word) for word in words)
    if program in NETWORK_PROGRAMS or (needed is not None and (not needed or needed & set(words)) and has_address):
        if not any(OWN_MACHINE.search(word) for word in words):
            yield f"reaches the network by the program {program}"


def folder_problems(call: ast.Call, patched: Set[str], assigned: Dict[str, ast.AST], path: Path, engine_root: Path) -> Iterator[str]:
    """Say which real folder a call reaches: the home folder, a fixed place that it writes, or the engine's own folder that it writes."""
    is_own_home = {"home", "expanduser", *HOME_VARIABLES} & patched
    for problem in call_problems(call, assigned):
        if problem.startswith("writes") or not is_own_home:
            yield problem
    written = call.args[1:2] if last_name(call.func) in COPYING else written_paths(call)
    for place in written:
        base = base_of(place, assigned)
        own = own_place(base, path) if base is not None else None
        if base is not None and (is_root(base, path, engine_root) or (own is not None and own.is_relative_to(engine_root))):
            yield f"writes into the engine's own folder by {last_name(call.func)}"
    builds = last_name(call.func) in PATH_BUILDERS
    for argument in (assigned.get(argument.id) if isinstance(argument, ast.Name) else argument for argument in (call.args if builds and not is_own_home else ())):
        read = argument.slice if isinstance(argument, ast.Subscript) and last_name(argument.value) == "environ" else argument.args[0] if isinstance(argument, ast.Call) and last_name(argument.func) == "getenv" and argument.args else None
        if isinstance(read, ast.Constant) and read.value in HOME_VARIABLES:
            yield f"builds a path on the variable {read.value} of the home folder"


def real_place_findings(files: Sequence[Path], folder: Path, engine_root: Path, agents: Collection[str]) -> List[Finding]:
    """Report each line of the tests among the Python files that touches something real, where the agents are the names of the programs of agents, with each path relative to the folder."""
    findings: List[Finding] = []
    root = Path(engine_root).resolve()
    for path in (path for path in map(Path, files) if TESTS_FOLDER in path.relative_to(folder).parts):
        tree = parse_python(path)
        imports, patched = imported_names(tree), patched_names(tree)
        serves = any(SERVERS.match(name) for name in imports.values()) or "HTTPServer" in imports
        problems: Dict[Tuple[int, str], None] = {}
        for nodes, assigned in scopes_with_values(tree):
            for call in (node for node in nodes if isinstance(node, ast.Call)):
                for problem in (*network_problems(call, imports, patched, serves), *program_problems(call, imports, patched, agents, assigned), *folder_problems(call, patched, assigned, path.resolve(), root)):
                    problems.setdefault((call.lineno, problem))
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, path), line, MESSAGE.format(problem=problem)) for line, problem in sorted(problems))
    return findings
