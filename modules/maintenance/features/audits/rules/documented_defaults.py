"""The part of the audit `restated_defaults` that judges texts: each sentence and table row of a document, and each comment, that names an option and states its default, as a number, a text, or in words. A document names an option by its key, and the module's declaration states the default."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterator, List, Mapping, NamedTuple, Sequence, Set, Tuple

from lib.documents.fences import fenced_line_indexes, is_fenced
from lib.options.options_table import END_LINE, START_LINE

from .document_text import BACKTICKED
from .findings import Finding, excerpt
from .files import CODE_SUFFIXES, DOCUMENT_SUFFIXES, read_lines, relative_name
from .python_code import python_texts
from .restated_defaults import AUDIT_NAME

# TYPES ---------------------------------------------------------------- #

# Where a stretch of a text starts and ends.
Stretch = Tuple[int, int]


class Option(NamedTuple):
    """One option of a declaration: its dotted name, its own name, and its default."""

    dotted: str
    name: str
    default: Any


class Statement(NamedTuple):
    """One sentence or table row of a text: its line, its text, and the cell that a table's heading calls the default, or -1."""

    line: int
    text: str
    default_cell: int = -1


class StatedNumber(NamedTuple):
    """One number of a text, in digits or in words: where it stands, its value, and the unit of time after it."""

    stretch: Stretch
    value: float
    unit: str


# CONSTANTS ---------------------------------------------------------------- #

SMALL_NUMBERS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty"
NUMBER_WORDS = {
    **{word: number for number, word in enumerate(SMALL_NUMBERS.split())},
    **{"thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90},
}
MULTIPLES = {"hundred": 100, "thousand": 1000, "million": 1000000}
# The words that are a number only before a unit of time, as in `half an hour`.
UNIT_WORDS = {"a": 1, "an": 1, "half": 0.5, "one": 1}

# Each unit of time in seconds, and where the name of an option holds one.
UNITS = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800}
UNIT_IN_NAME = re.compile(rf"(?:^|_)({'|'.join(UNITS)})s?(?:_|$)")
UNIT_AFTER = re.compile(rf"[`\"']*[ -]?({'|'.join(UNITS)})s?\b", re.IGNORECASE)

NUMBER = re.compile(r"(?<![\w.#-])(\d[\d,]*(?:\.\d+)?|\.\d+)( ?k\b|%)?(?!\w|[.-]\d)")
SPELLED_NUMBER = re.compile(rf"\b(?:half an?|(?:(?:{'|'.join((*NUMBER_WORDS, *MULTIPLES))}|an?|and)[ -])*(?:{'|'.join((*NUMBER_WORDS, *MULTIPLES))}|an?))\b", re.IGNORECASE)
RANGE = re.compile(r"\b(?:from|between) `?[\d,.]+`? (?:to|and|up to) `?[\d,.]+`?")

# The words by which a sentence says that a value holds where nobody sets another. An option that takes or keeps its default says nothing of what it is.
DEFAULT_WORDS = re.compile(
    r"(?<!keeps its )(?<!takes its )\bdefault(?:s|ed)?\b|\bout of the box\b|\bas (?:shipped|delivered)\b|\bships? (?:with|as)\b|\binitially\b|\bnormally\b|\bstarts? out\b"
    r"|\bunless\b|\b(?:if|when|where|until) (?:no|nobody|nothing|not|unset|left|a profile|(?:a|the) \w+ (?:does not|leaves|sets|states no|says otherwise))\b|\bwithout an? (?:setting|value)\b",
    re.IGNORECASE,
)
# The word itself with what ties it to the value right after it, whatever that value is.
SAYS_DEFAULT = re.compile(r"\bdefaults?(?: value)?(?: (?:is|to|of|are|being))?[ :=(]*[`\"]?$", re.IGNORECASE)

# What stands before a value that is made up for an example.
EXAMPLE_START = re.compile(r"\b(?:such as|as in|for example|for instance|e\.g\.|say)\b[^.;()]{0,40}$", re.IGNORECASE)

ON_WORDS = "active|enabled|on|switched on|true|turned on"
OFF_WORDS = "disabled|false|inactive|off|switched off|turned off"
SWITCH = re.compile(rf"\b(?:{ON_WORDS}|{OFF_WORDS})\b", re.IGNORECASE)

# The most characters between two parts of one statement, and the smallest number that is a default without a word that says so.
MOST_CHARS_BETWEEN = 45
SMALLEST_TELLING_NUMBER = 10

# What ties a number to the name of an option before it.
TIED_TO_NAME = re.compile(r"^`? ?(?:[(:=,]|is|are|of|holds|at|equals)? ?(?:set to |an? |about )?[`\"(]?$", re.IGNORECASE)

# The start of a sentence that goes on about what the one before it names.
CARRIED_ON = re.compile(r"^(?:it|its|that|this|the (?:default|value|option)|by default|unless|default)\b", re.IGNORECASE)

BREAK = re.compile(r"[;!?]|\. ")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z`*\[(\"0-9])")
BLOCK_START = re.compile(r"^\s*(?:[-*+]|\d+\.)\s|^\s*$|^\s*[#|<>]")
TABLE_MARK = "|"
CELL_MARK = re.compile(r"(?<!\\)\|")

# The parts of an option's name that say how it is counted and not what it is.
COUNTING_WORDS = ("chars", "limit", "percent", "tokens")
SMALLEST_NAME_WORD = 4
WORD_STEM_CHARS = 5

MESSAGE = "states the default of the option {option}, which the module's declaration states"

# HELPERS ---------------------------------------------------------------- #


def options_of(declared: Mapping[str, Any], prefix: str = "") -> List[Option]:
    """List each option of a declaration that has a default to state, a group and an object walked to their keys."""
    found: List[Option] = []
    for name, value in declared.items():
        if isinstance(value, dict):
            found.extend(options_of(value, f"{prefix}{name}."))
        elif value not in ("", None, []):
            found.append(Option(f"{prefix}{name}", str(name), value))
    return found


def is_beside(text: str, one: Stretch, other: Stretch) -> bool:
    """Tell whether two stretches of a text stand close to each other in one clause."""
    first, second = sorted((one, other))
    between = text[first[1] : second[0]]
    return len(between) <= MOST_CHARS_BETWEEN and not BREAK.search(between)


def without_code_marks(value: Any) -> str:
    """Give a value as JSON without white space, as a text may write it in a code span."""
    return re.sub(r"\s", "", json.dumps(value))


# CORE - STATEMENTS ---------------------------------------------------------------- #


def table_cells(row: str) -> List[str]:
    """Split a table's row into its cells."""
    return [cell.strip() for cell in CELL_MARK.split(row.strip().strip(TABLE_MARK))]


def sentences_of(line: int, text: str) -> List[Statement]:
    """Split a text that starts on a line into its sentences."""
    return [Statement(line, sentence) for sentence in SENTENCE_END.split(text) if sentence.strip()]


def row_statements(lines: Sequence[str], left_out: Set[int]) -> List[Statement]:
    """List the rows of a document's tables below their headings, each with the cell that the heading calls the default."""
    found: List[Statement] = []
    heading = ""
    for index, line in enumerate(lines):
        is_row = line.lstrip().startswith(TABLE_MARK) and index not in left_out
        if is_row and heading:
            cells = table_cells(heading)
            found.append(Statement(index + 1, line, next((place for place, cell in enumerate(cells) if DEFAULT_WORDS.search(cell)), -1)))
        heading = (heading or line) if is_row else ""
    return found


def prose_statements(lines: Sequence[str], left_out: Set[int]) -> List[Statement]:
    """List the sentences of a document outside its tables, a paragraph that goes over several lines read as one text."""
    found: List[Statement] = []
    first, text = 0, ""
    for index, line in enumerate(lines):
        is_prose = index not in left_out and not line.lstrip().startswith(TABLE_MARK)
        if is_prose and text and not BLOCK_START.match(line):
            text = f"{text} {line.strip()}"
            continue
        found.extend(sentences_of(first, text))
        first, text = index + 1, line if is_prose else ""
    return found + sentences_of(first, text)


def generated_lines(lines: Sequence[str]) -> Set[int]:
    """Give the indexes of the lines of the generated table of options."""
    starts = [index for index, line in enumerate(lines) if line.strip() == START_LINE]
    ends = [index for index, line in enumerate(lines) if line.strip() == END_LINE]
    return set(range(starts[0], ends[-1] + 1)) if starts and ends else set()


def statements_of(path: Path) -> List[Statement]:
    """List what a file states in prose, in line order: the sentences and rows of a document, the comments and docstrings of code, and the lines of any other file."""
    lines = read_lines(path)
    if path.suffix in DOCUMENT_SUFFIXES:
        left_out = fenced_line_indexes(lines) | generated_lines(lines)
        return sorted(prose_statements(lines, left_out) + row_statements(lines, left_out), key=lambda statement: statement.line)
    numbered = python_texts(path, lines) if path.suffix in CODE_SUFFIXES else enumerate(lines, start=1)
    return [sentence for number, line in numbered for sentence in sentences_of(number, line)]


# CORE - NUMBERS ---------------------------------------------------------------- #


def spelled_value(words: str) -> float:
    """Give the number that some words spell, such as `five thousand` and `half an`."""
    if words.startswith("half"):
        return UNIT_WORDS["half"]
    total, current = 0, 0
    for word in re.split(r"[ -]+", words):
        if word in MULTIPLES and MULTIPLES[word] > MULTIPLES["hundred"]:
            total, current = total + (current or 1) * MULTIPLES[word], 0
        elif word in MULTIPLES:
            current = (current or 1) * MULTIPLES[word]
        else:
            current += NUMBER_WORDS.get(word, 0)
    return total + current


def unit_after(text: str, place: int) -> str:
    """Give the unit of time that stands after a place of a text, or an empty text."""
    match = UNIT_AFTER.match(text[place:])
    return match.group(1).lower() if match else ""


def numbers_in(text: str) -> Iterator[StatedNumber]:
    """Give each number of a text, in digits or in words, those of a range left out."""
    text = RANGE.sub(lambda match: " " * len(match.group(0)), text)
    for match in NUMBER.finditer(text):
        is_in_thousands = (match.group(2) or "").strip() == "k"
        yield StatedNumber(match.span(), float(match.group(1).replace(",", "")) * (1000 if is_in_thousands else 1), unit_after(text, match.end()))
    for match in SPELLED_NUMBER.finditer(text):
        words, unit = match.group(0).lower(), unit_after(text, match.end())
        if unit or words not in UNIT_WORDS:
            yield StatedNumber(match.span(), UNIT_WORDS.get(words) or spelled_value(words), unit)


def is_default(number: StatedNumber, option: Option) -> bool:
    """Tell whether a number is the default of an option, also in another unit of time, and a share also in percent."""
    own_unit = UNIT_IN_NAME.search(option.name)
    if number.unit and own_unit:
        return number.value * UNITS[number.unit] == option.default * UNITS[own_unit.group(1)]
    return number.value == option.default or (0 < option.default < 1 and number.value == option.default * 100)


def is_telling(number: StatedNumber) -> bool:
    """Tell whether a number is large enough that a text hardly holds it by chance."""
    return number.value * UNITS.get(number.unit, 1) >= SMALLEST_TELLING_NUMBER


# CORE - ONE STATEMENT ---------------------------------------------------------------- #


def places_named(text: str, option: Option) -> List[Stretch]:
    """List where a text names an option: in a code span by its own name or the end of its dotted one, or outside one by a name that no plain word is."""
    if option.name not in text:
        return []
    spans = [match.span(1) for match in BACKTICKED.finditer(text)]
    found: List[Stretch] = []
    for match in re.finditer(rf"(?<![\w-])(?:[\w-]+\.)*{re.escape(option.name)}(?![\w-]|\.\w)", text):
        stated = match.group(0)
        is_its_name = f".{stated}".endswith(f".{option.dotted}") or f".{option.dotted}".endswith(f".{stated}")
        if is_its_name and ("_" in option.name or is_fenced(spans, match.start())):
            found.append(match.span())
    return found


def default_places(text: str) -> List[Stretch]:
    """List where a text speaks of what holds by default."""
    return [match.span() for match in DEFAULT_WORDS.finditer(text)]


def states_number(text: str, option: Option, named: Sequence[Stretch]) -> bool:
    """Tell whether a text that names an option states its default as a number, or another number as the default."""
    defaults = default_places(text)
    for number in numbers_in(text):
        start, _end = number.stretch
        if is_fenced(named, start):
            continue
        if SAYS_DEFAULT.search(text[:start]):
            return True
        if not is_default(number, option):
            continue
        if any(is_beside(text, number.stretch, place) for place in defaults):
            return True
        is_tied = any(TIED_TO_NAME.match(text[end:start]) for _start, end in named)
        if (is_tied or is_telling(number)) and not EXAMPLE_START.search(text[:start]):
            return True
    return False


def states_switch(text: str, named: Sequence[Stretch]) -> bool:
    """Tell whether a text says of an option that it is on or off by default."""
    switches = [match.span() for match in SWITCH.finditer(text) if not is_fenced(named, match.start())]
    return any(is_beside(text, switch, place) for switch in switches for place in default_places(text))


def states_text(text: str, option: Option, named: Sequence[Stretch]) -> bool:
    """Tell whether a text says of the default of an option, a text or a list, that it holds by default, or holds a list whole as it is declared."""
    is_list = isinstance(option.default, list)
    if is_list and any(re.sub(r"\s", "", span) == without_code_marks(option.default) for span in BACKTICKED.findall(text)):
        return True
    places: List[Stretch] = []
    for item in option.default if is_list else [option.default]:
        value = re.escape(item if isinstance(item, str) else json.dumps(item))
        match = next((match for match in re.finditer(rf"(?<![\w-]){value}(?![\w-])", text) if not is_fenced(named, match.start())), None)
        if match is None:
            return False
        places.append(match.span())
    whole = (min(start for start, _end in places), max(end for _start, end in places))
    return any(is_beside(text, whole, place) or is_fenced([whole], place[0]) for place in default_places(text))


def states_default(text: str, option: Option, named: Sequence[Stretch]) -> bool:
    """Tell whether a text about an option, which it names at some places, states its default."""
    if isinstance(option.default, bool):
        return states_switch(text, named)
    return (states_number if isinstance(option.default, (int, float)) else states_text)(text, option, named)


def fills_default_cell(statement: Statement) -> bool:
    """Tell whether a table's row states something in the cell of the default."""
    cells = table_cells(statement.text)
    return 0 <= statement.default_cell < len(cells) and bool(cells[statement.default_cell].strip("`- "))


def describes(text: str, option: Option) -> bool:
    """Tell whether a text speaks of an option without its name: it has every telling word of the name, and says of the option's number that it holds by default."""
    words = [word for word in option.name.split("_") if len(word) >= SMALLEST_NAME_WORD and word not in COUNTING_WORDS and not UNIT_IN_NAME.search(word)]
    is_number = isinstance(option.default, (int, float)) and not isinstance(option.default, bool)
    if not words or not is_number or not all(re.search(rf"\b{re.escape(word[:WORD_STEM_CHARS])}", text, re.IGNORECASE) for word in words):
        return False
    numbers = [number for number in numbers_in(text) if is_telling(number) and is_default(number, option)]
    return any(is_beside(text, number.stretch, place) for number in numbers for place in default_places(text))


def option_stated(statement: Statement, before: str, options: Sequence[Option]) -> str:
    """Give the dotted name of the option whose default a statement states, or an empty text. A sentence that goes on about what the one before it names counts for that option."""
    text = statement.text
    naming = [(option, named) for option in options for named in [places_named(text, option)] if named]
    if naming:
        return next((option.dotted for option, named in naming if fills_default_cell(statement) or states_default(text, option, named)), "")
    if CARRIED_ON.match(text.lstrip("*_ ")) and default_places(text):
        carried = [option for option in options if places_named(before, option)]
        return next((option.dotted for option in carried if states_default(text, option, [])), "")
    return next((option.dotted for option in options if describes(text, option)), "") if default_places(text) else ""


# CORE - DOCUMENTED DEFAULTS ---------------------------------------------------------------- #


def file_problems(path: Path, options: Sequence[Option]) -> List[Tuple[int, str, str]]:
    """List each line of a file that states the default of an option, with the option and the statement, each option once for a line."""
    found: List[Tuple[int, str, str]] = []
    before = ""
    for statement in statements_of(path):
        option = option_stated(statement, before, options)
        before = statement.text
        if option and (statement.line, option) not in [(line, stated) for line, stated, _text in found]:
            found.append((statement.line, option, statement.text))
    return found


def documented_default_findings(files: Sequence[Path], folder: Path, declarations: Sequence[Mapping[str, Any]]) -> List[Finding]:
    """Report each sentence, table row, and comment of the files that states the default of an option of the declarations, each given as the options with their defaults, with each path relative to the folder. A code fence and the generated table of options are left out."""
    options = list({(option.dotted, without_code_marks(option.default)): option for declared in declarations for option in options_of(declared)}.values())
    return [
        Finding(AUDIT_NAME, relative_name(folder, path), line, f"{MESSAGE.format(option=option)}, in the text \"{excerpt(text.strip())}\"")
        for path in (map(Path, files) if options else ())
        for line, option, text in file_problems(path, options)
    ]
