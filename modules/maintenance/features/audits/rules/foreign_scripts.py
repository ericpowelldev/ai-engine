"""The audit `foreign_scripts`: each text or line of code of a module that needs a script of another module, by the script's name or by a path into that module. A module may name another module, its skills, and its texts, and only its own scripts."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Collection, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.file_names import MODULES_FOLDER_NAME
from lib.documents.item import SCRIPTS_FOLDER

from ..declared import CONTENT_FOLDER
from .document_text import BACKTICKED
from .findings import Finding, excerpt
from .files import FIXTURES_FOLDER, TESTS_FOLDER, list_text_files, read_lines, relative_name
from .python_code import PATH_CALLS, PYTHON_SUFFIX, docstring_nodes, last_name, named_constants, nodes_of, parse_python, python_texts, value_of

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class OtherScripts:
    """What a module may not name: the folder names of the other modules, and each script that only another module has, with that module's folder name."""

    modules: Tuple[str, ...]
    scripts: Mapping[str, str]


# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "foreign_scripts"

# The folders at the root of a module, by which a path that starts with a module's folder name is a path into it.
ROOT_FOLDERS = (FEATURES_FOLDER_NAME, CONTENT_FOLDER, "docs", "audit", TESTS_FOLDER, FIXTURES_FOLDER)

# The constants of the engine that hold the name of the folder of the modules.
FOLDER_CONSTANTS = {"MODULES_FOLDER_NAME": MODULES_FOLDER_NAME}

# The calls that build the line or the command that starts a script, and the word of the entry script that does.
RUN_CALL = re.compile(r"run_line$|script_command$|(?:run|start)_script$")
RUN_WORD = "run"

# The words before a script's name in a sentence: any name after the first ones is a script, and after the second ones only a name that no plain word is.
NAMED_AS_A_SCRIPT = r"(?:\bscripts?|\bruns?|\brunning|\bstarts?|\bstarting|\bcalls?|\bcalling|\blaunch(?:es)?|\binvokes?|\bexecutes?)"
NAMED_AS_A_MEANS = r"(?:\bwith|\bby|\bthrough|\bvia|\buses?|\busing|\boutput of|\bresult of|\bprinted by)"
ARTICLES = r"(?: (?:the|its|a|an|module's))*"

# A script's placeholder. In an amendment it stands for a script of the module whose text is amended.
AMENDMENTS_FOLDER = "amendments"
SCRIPT_PLACEHOLDER = re.compile(r"\{\{SCRIPT:([\w-]+)\}\}")

# The rest of a line that starts a script: the module's path and the script's name, each option with its value left out.
RUN_LINE = re.compile(rf"\bengine\.py[\"']* {RUN_WORD}\b(?P<rest>[^`\n]*)")
PLACEHOLDER = re.compile(r"<[^<>]*>|\[[^\[\]]*\]")
OPTION = re.compile(r"--[\w-]+(?:[ =]\S+)?")

# HELPERS ---------------------------------------------------------------- #


def other_scripts(own: Collection[str], others: Mapping[str, Collection[str]]) -> OtherScripts:
    """Give what a module may not name, from its own script names and those of each other module by its folder name."""
    scripts: Dict[str, str] = {}
    for module, names in others.items():
        for name in sorted(set(names) - set(own)):
            scripts.setdefault(name, module)
    return OtherScripts(tuple(sorted(others)), scripts)


def path_pattern(modules: Sequence[str]) -> Optional["re.Pattern[str]"]:
    """Compile the pattern of a path into one of the modules: one that goes on after the module's folder, or that a run of a script takes."""
    if not modules:
        return None
    any_module = "|".join(map(re.escape, modules))
    # The folder name `content` is also a folder of each module, where a content-type follows it.
    from_root = "|".join(map(re.escape, ROOT_FOLDERS))
    below = rf"(?:(?:engine:)?{MODULES_FOLDER_NAME}/|\.\./)(?P<below>{any_module})/[\w.<~]"
    beside = rf"(?P<beside>{any_module})/(?:{from_root})(?:/|\b(?![\w-]))"
    run = rf"\bengine\.py[\"']* {RUN_WORD}\b[^`\n]*?[\s\"'](?:engine:)?(?:[\w./<>-]+/)?(?P<run>{any_module})[\"']? +[\w<]"
    return re.compile(rf"(?<![\w-])(?:{below})|(?<![\w./-]){beside}|{run}")


def module_in_path(text: str, pattern: Optional["re.Pattern[str]"]) -> str:
    """Give the module into which a path of a text leads, or an empty text."""
    match = pattern.search(text) if pattern is not None else None
    return next((name for name in match.groups() if name), "") if match else ""


def is_plain_word(name: str) -> bool:
    """Tell whether the name of a script is a word that a text also uses for another thing."""
    return name.isalpha()


def script_of_run_line(line: str) -> str:
    """Give the script that a line which starts one names after the module's path, or an empty text."""
    match = RUN_LINE.search(line)
    words = OPTION.sub(" ", PLACEHOLDER.sub("<>", match.group("rest"))).split() if match else []
    return words[1].strip("\"'") if len(words) > 1 else ""


# CORE - TEXTS ---------------------------------------------------------------- #


def scripts_in_text(line: str, scripts: Mapping[str, str]) -> List[str]:
    """List the scripts of other modules that a line of a text names: in a line that starts one, in a code span after the words that start a script, beside the word `script`, or by the name of its file."""
    found = [name for name in (script_of_run_line(line),) if name in scripts]
    for span in BACKTICKED.finditer(line):
        words = span.group(1).split()
        name = words[0].rsplit("/", 1)[-1] if words else ""
        if name not in scripts:
            continue
        before, after = line[: span.start()], line[span.end() :]
        is_named = re.search(rf"{NAMED_AS_A_SCRIPT}{ARTICLES} $", before, re.IGNORECASE) or re.match(r" scripts?\b", after)
        is_a_means = not is_plain_word(name) and re.search(rf"{NAMED_AS_A_MEANS}{ARTICLES} $", before, re.IGNORECASE)
        if is_named or is_a_means or name.endswith(PYTHON_SUFFIX) or "--" in span.group(1):
            found.append(name)
    outside = BACKTICKED.sub(lambda span: " " * len(span.group(0)), line)
    for name in scripts:
        if re.search(rf"(?<![\w-])(?:the script {re.escape(name)}|the {re.escape(name)} script)(?![\w-])", outside, re.IGNORECASE):
            found.append(name)
    return list(dict.fromkeys(found))


def placeholder_problems(lines: Sequence[str], scripts: Mapping[str, str]) -> List[Tuple[int, str]]:
    """List the lines of an amendment that name a script of another module by its placeholder."""
    named = ((number, name) for number, line in enumerate(lines, start=1) for name in SCRIPT_PLACEHOLDER.findall(line))
    return [(number, f"names the script {name} of the module {scripts[name]} by its placeholder") for number, name in named if name in scripts]


def text_problems(lines: Iterable[Tuple[int, str]], others: OtherScripts, pattern: Optional["re.Pattern[str]"]) -> List[Tuple[int, str]]:
    """List the numbered lines of a text that need a script of another module, or a file in one."""
    found: List[Tuple[int, str]] = []
    by_module = re.compile(rf"\bscripts? of (?:the )?(?:module )?`?(?:engine-)?({'|'.join(map(re.escape, others.modules))})\b(?![\w-])") if others.modules else None
    for number, line in lines:
        names = scripts_in_text(line, others.scripts)
        found.extend((number, f"names the script {name} of the module {others.scripts[name]}") for name in names)
        module = module_in_path(line, pattern)
        if module and not names:
            found.append((number, f"names a path into the module {module}"))
        named = by_module.search(line) if by_module and not names and not module else None
        if named:
            found.append((number, f"names a script of the module {named.group(1)}"))
    return found


# CORE - CODE ---------------------------------------------------------------- #


def stated_path(node: Optional[ast.AST], constants: Mapping[str, Any]) -> str:
    """Give the text of a path as far as code states it, with a hole for each other part: a text, one that is filled in, a sum, or parts joined by `/` or by a call."""
    if isinstance(node, ast.JoinedStr):
        return "".join(str(piece.value) if isinstance(piece, ast.Constant) else stated_path(getattr(piece, "value", None), constants) for piece in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Div)):
        joint = "/" if isinstance(node.op, ast.Div) else ""
        return joint.join((stated_path(node.left, constants), stated_path(node.right, constants)))
    if isinstance(node, ast.Call) and last_name(node.func) in PATH_CALLS:
        base = [node.func.value] if isinstance(node.func, ast.Attribute) and last_name(node.func) == "joinpath" else []
        return "/".join(stated_path(part, constants) for part in [*base, *node.args])
    value = value_of(node, {**FOLDER_CONSTANTS, **constants})
    return value if isinstance(value, str) else "<>"


def run_script_name(node: ast.AST, constants: Mapping[str, Any], scripts: Mapping[str, str]) -> str:
    """Give the script of another module that a node starts, as an argument of a call that builds the line of a script or in the list of a command, or an empty text."""
    if isinstance(node, ast.Call) and RUN_CALL.search(last_name(node.func)):
        parts = [*node.args, *(keyword.value for keyword in node.keywords)]
    elif isinstance(node, (ast.List, ast.Tuple)) and any(isinstance(part, ast.Constant) and part.value == RUN_WORD for part in node.elts):
        parts = list(node.elts)
    else:
        return ""
    values = (value_of(part, constants) for part in parts)
    return next((value for value in values if isinstance(value, str) and value in scripts), "")


def code_problems(path: Path, lines: Sequence[str], others: OtherScripts, pattern: Optional["re.Pattern[str]"]) -> List[Tuple[int, str]]:
    """List the lines of a Python file that name a path into another module, in a comment too, or that start a script of one."""
    tree = parse_python(path)
    constants, skipped = named_constants(tree), docstring_nodes(tree)
    found = dict(text_problems(python_texts(path, lines), others, pattern))
    for node in nodes_of(tree):
        name = run_script_name(node, constants, others.scripts)
        if name:
            found.setdefault(node.lineno, f"starts the script {name} of the module {others.scripts[name]}")
        if isinstance(node, (ast.BinOp, ast.Call, ast.JoinedStr, ast.Constant)) and id(node) not in skipped:
            module = module_in_path(stated_path(node, constants), pattern)
            if module:
                found.setdefault(node.lineno, f"builds a path into the module {module}")
    return sorted(found.items())


# CORE - FOREIGN SCRIPTS ---------------------------------------------------------------- #


def scripts_of_modules(modules: Mapping[Path, Mapping[str, str]]) -> Dict[Path, Set[str]]:
    """Give the script names of each module, from its folder and the scripts that its `module.json` declares: the names declared, and the file of each script there or in a `scripts/` folder of its content. A file name that the code of the modules holds twice stands for no one script."""
    files = Counter(path.name for folder in modules for path in list_text_files(folder, (PYTHON_SUFFIX,), with_tests=False))
    found: Dict[Path, Set[str]] = {}
    for folder, declared in modules.items():
        places = [*(path for path in declared.values() if isinstance(path, str)), *(path.name for path in Path(folder).glob(f"{CONTENT_FOLDER}/**/{SCRIPTS_FOLDER}/*{PYTHON_SUFFIX}"))]
        found[folder] = {*declared, *(Path(place).name for place in places if files[Path(place).name] == 1)}
    return found


def foreign_script_findings(files: Sequence[Path], folder: Path, own: Collection[str], others: Mapping[str, Collection[str]]) -> List[Finding]:
    """Report each line of the files, texts and Python code, that names a script of another module or a path into one, given the script names of the module itself and of each other module by its folder name, with each path relative to the folder."""
    outside = other_scripts(own, others)
    pattern = path_pattern(outside.modules)
    findings: List[Finding] = []
    for path in map(Path, files):
        lines = read_lines(path)
        problems = code_problems(path, lines, outside, pattern) if path.suffix == PYTHON_SUFFIX else text_problems(enumerate(lines, start=1), outside, pattern)
        problems += placeholder_problems(lines, outside.scripts) if AMENDMENTS_FOLDER in path.relative_to(folder).parts else []
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, path), number, f"the line {problem}: \"{excerpt(lines[number - 1].strip())}\"") for number, problem in problems)
    return findings
