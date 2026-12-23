"""The audit `repeated_lines`: a long line that appears in more than one place of some files, or also in the other files given, and in code, the value of a constant and a stretch of a shell script that do. Other code is left out, since `repeated_functions` judges it, and so are a code fence, a line of an example, and a line that a template asks for, since every copy of the template holds it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, List, NamedTuple, Sequence, Tuple

from baseline.file_names import MODULES_FOLDER_NAME
from lib.documents.fences import fenced_line_indexes

from .findings import Finding, excerpt
from .files import CODE_SUFFIXES, DOCUMENT_SUFFIXES, read_lines, relative_name
from .python_code import PYTHON_SUFFIX, last_name, parse_python

# TYPES ---------------------------------------------------------------- #


class Judged(NamedTuple):
    """One thing of a file that no other place may repeat: its line, the text that is the same wherever it is repeated, the line as a message shows it, and whether another module may have the same by chance."""

    number: int
    key: str
    shown: str
    is_of_its_module: bool = False


# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "repeated_lines"
MIN_LINE_CHARS = 40
IGNORED_STARTS = ("#", "//", "import ", "from ", "|---", "<!--")
# The metadata of an entry in JSON and in frontmatter, its dates and free texts, which entries may rightly share.
METADATA_STARTS = tuple(start for key in ("background", "date_created", "date_modified", "enforced_by", "metadata") for start in (f'"{key}":', f"{key}:"))
LIST_MARKER = "- "
SHOWN_PLACES = 5

# The folder of a target whose files show again what its templates and its documents give.
EXAMPLES_FOLDER = "examples"

# A pointer to a text that is kept in one place, which is how a line avoids being repeated.
POINTER_PATTERN = re.compile(r"\{\{[^{}]+\}\}")
TABLE_MARK = "|"

LANGUAGE_NAME = re.compile(r"^__\w+__$")

# What a constant's value is made of when the file states it whole, with nothing taken from elsewhere or from the file's own place.
STATED_NODES = (ast.Constant, ast.JoinedStr, ast.FormattedValue, ast.Dict, ast.List, ast.Set, ast.Tuple, ast.Call, ast.Attribute, ast.Name, ast.BinOp, ast.UnaryOp, ast.operator, ast.unaryop, ast.expr_context, ast.keyword)
STATED_NAMES = frozenset({"compile", "dict", "frozenset", "list", "re", "set", "tuple"})
SET_CALLS = ("frozenset", "set")
PATTERN_CALL = "compile"

# The fewest characters that the texts of a value hold together: of a value of several parts or a pattern, and of one text alone, since a single word names a thing wherever it is typed.
MIN_VALUE_CHARS = 6
MIN_TEXT_CHARS = 20

# The numbers that say nothing of where they are from.
COMMON_NUMBERS = (-1, 0, 1)

# The lines of a shell script that many scripts begin or go through their input with.
SHELL_IDIOM = re.compile(r"\$\{?(?:0|BASH_SOURCE)\b|^(?:case|elif|for|if|set|shopt|while)\s")
SHELL_STRETCH_LINES = 4

# HELPERS ---------------------------------------------------------------- #


def own_text(line: str) -> str:
    """Give what a line says itself: without its pointers to texts kept elsewhere, and of a table's row the longest cell."""
    said = POINTER_PATTERN.sub("", line)
    return max((cell.strip() for cell in said.split(TABLE_MARK)), key=len) if said.startswith(TABLE_MARK) else said


def counts_as_repeatable(line: str) -> bool:
    """Tell whether a stripped line says enough itself and is no comment, import, table rule, or metadata."""
    return len(own_text(line)) >= MIN_LINE_CHARS and not line.startswith(IGNORED_STARTS + METADATA_STARTS)


def is_stated_whole(value: ast.AST) -> bool:
    """Tell whether a value says enough itself and takes nothing from another name."""
    nodes = list(ast.walk(value))
    if not all(isinstance(node, STATED_NODES) for node in nodes) or any(isinstance(node, ast.Name) and node.id not in STATED_NAMES for node in nodes):
        return False
    texts = [str(node.value) if isinstance(node, ast.Constant) else node.arg or "" for node in nodes if isinstance(node, (ast.Constant, ast.keyword))]
    is_one_text = len(texts) == 1 and not (isinstance(value, ast.Call) and last_name(value.func) == PATTERN_CALL)
    return sum(map(len, texts)) >= (MIN_TEXT_CHARS if is_one_text else MIN_VALUE_CHARS)


def value_key(value: ast.AST) -> str:
    """Give the text that is the same for each way to write one value: the members of a set in one order, however the set is made."""
    made_of = value.args[0] if isinstance(value, ast.Call) and last_name(value.func) in SET_CALLS and value.args else value
    if isinstance(made_of, ast.Set) or (made_of is not value and isinstance(made_of, (ast.List, ast.Tuple))):
        return "set " + " ".join(sorted(map(ast.dump, made_of.elts)))
    return ast.dump(value)


def stated_number(value: ast.AST) -> str:
    """Give the number that a value states, or an empty text for any other value and for a number that says nothing."""
    try:
        number = ast.literal_eval(value)
    except (ValueError, TypeError, SyntaxError):
        return ""
    return str(number) if type(number) in (int, float) and number not in COMMON_NUMBERS else ""


def judged_constants(path: Path) -> List[Judged]:
    """List the constants at the top level of a Python file and of its classes that another may not repeat: those whose values it states whole, by the value alone, and those of a number, by the name too and in one module, since two modules can wait as long by chance."""
    text, tree = "\n".join(read_lines(path)), parse_python(path)
    found: List[Judged] = []
    for node in [*tree.body, *(member for holder in tree.body if isinstance(holder, ast.ClassDef) for member in holder.body)]:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) and node.value else []
        names = [target.id for target in targets if isinstance(target, ast.Name) and not LANGUAGE_NAME.match(target.id)]
        number = stated_number(node.value) if names else ""
        if number or (names and is_stated_whole(node.value)):
            found.append(Judged(node.lineno, f"{names[0]} = {number}" if number else value_key(node.value), " ".join((ast.get_source_segment(text, node) or names[0]).split()), bool(number)))
    return found


def judged_shell(lines: Sequence[str]) -> List[Judged]:
    """List the long lines of a shell script and each stretch of a few lines that is long enough together, its comments, its empty lines, and its idioms left out."""
    code = [(number, " ".join(line.split())) for number, line in enumerate(lines, start=1) if line.strip() and not line.lstrip().startswith("#")]
    found = [Judged(number, line, line) for number, line in code if len(line) >= MIN_LINE_CHARS and not SHELL_IDIOM.search(line)]
    for place in range(len(code) - SHELL_STRETCH_LINES + 1):
        stretch = [line for _number, line in code[place : place + SHELL_STRETCH_LINES]]
        if sum(map(len, stretch)) >= MIN_LINE_CHARS and not any(map(SHELL_IDIOM.search, stretch[:1])):
            found.append(Judged(code[place][0], "\n".join(stretch), " ".join(stretch)))
    return sorted(found)


def judged_lines(path: Path) -> List[Judged]:
    """List what a file holds that is judged: the constants of a Python file, the code of a shell script, and each countable line of any other file, those in a code fence of a document left out."""
    if path.suffix == PYTHON_SUFFIX:
        return judged_constants(path)
    lines = read_lines(path)
    if path.suffix in CODE_SUFFIXES:
        return judged_shell(lines)
    fenced = fenced_line_indexes(lines) if path.suffix in DOCUMENT_SUFFIXES else set()
    stripped = [(index + 1, line.strip()) for index, line in enumerate(lines) if index not in fenced]
    return [Judged(number, line, line) for number, line in stripped if counts_as_repeatable(line)]


def module_of(name: str) -> str:
    """Give the folder of the module that a file of the engine is in, by its relative name, or an empty text for a file of no module and of a module alone."""
    parts = name.split("/")
    return "/".join(parts[:2]) if parts[0] == MODULES_FOLDER_NAME else ""


def places_by_key(files: Sequence[Path], folder: Path, prefix: str = "") -> Dict[str, List[Tuple[str, Judged]]]:
    """Group the places of what is judged in the files, those of the examples left out, by what is the same in each, with each path relative to the folder and shown after the prefix."""
    places: Dict[str, List[Tuple[str, Judged]]] = {}
    for path in map(Path, files):
        name = relative_name(folder, path)
        for judged in judged_lines(path) if not name.startswith(f"{EXAMPLES_FOLDER}/") else ():
            key = f"{module_of(name)} {judged.key}" if judged.is_of_its_module else judged.key
            places.setdefault(key, []).append((prefix + name, judged))
    return places


def goes_on_from(earlier: Sequence[Tuple[str, Judged]], places: Sequence[Tuple[str, Judged]]) -> bool:
    """Tell whether the places of some code lie the same few lines behind those of other code, so that both are one repeated stretch."""
    steps = {judged.number - before.number for (_path, before), (_other, judged) in zip(earlier, places)}
    return [path for path, _judged in earlier] == [path for path, _judged in places] and len(steps) == 1 and 0 <= steps.pop() <= SHELL_STRETCH_LINES


def describe_places(line: str, places: List[Tuple[str, Judged]]) -> str:
    """Say how often a line appears and in which files, showing the first places and the line in a short form."""
    shown = ", ".join(path for path, _judged in places[:SHOWN_PLACES])
    more = f" and {len(places) - SHOWN_PLACES} more" if len(places) > SHOWN_PLACES else ""
    return f"the line \"{excerpt(line)}\" appears {len(places)} times: {shown}{more}"


def is_asked_for(line: str, templates: Sequence[str]) -> bool:
    """Tell whether the text of a template holds a line, its list marker left out."""
    text = line[len(LIST_MARKER) :] if line.startswith(LIST_MARKER) else line
    return any(text in template for template in templates)


# CORE - REPEATED LINES ---------------------------------------------------------------- #


def repeated_line_findings(files: Sequence[Path], folder: Path, others: Sequence[Path] = (), others_folder: Path = Path(), others_prefix: str = "", templates: Sequence[Path] = ()) -> List[Finding]:
    """Report each line, constant, and stretch of shell code of the files that appears in two or more places among the files and the others (more files, shown after the prefix and relative to their own folder), at its first place among the files."""
    own = places_by_key(files, folder)
    own_paths = {Path(path).resolve() for path in files}
    elsewhere = places_by_key([path for path in map(Path, others) if path.resolve() not in own_paths], others_folder, others_prefix)
    asked = ["\n".join(read_lines(Path(path))) for path in templates]
    findings: List[Finding] = []
    latest: List[Tuple[str, Judged]] = []
    for key, places in own.items():
        every_place = places + elsewhere.get(key, [])
        path, judged = places[0]
        if len(every_place) < 2 or is_asked_for(judged.shown, asked):
            continue
        is_of_a_stretch = Path(path).suffix in CODE_SUFFIXES and Path(path).suffix != PYTHON_SUFFIX and goes_on_from(latest, every_place)
        latest = every_place
        if not is_of_a_stretch:
            findings.append(Finding(AUDIT_NAME, path, judged.number, describe_places(judged.shown, every_place)))
    return findings
