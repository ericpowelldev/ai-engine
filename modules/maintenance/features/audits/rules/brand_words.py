"""The scan for brand words: each line of a text file that names a brand as a whole word, in any case, or holds a product word or a product name that a brand's agent module lists. The name of a brand's own module, `agent-<brand>`, names no brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
import tokenize
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, Iterator, List, Sequence, Set, Tuple

from lib.forms.product_words import PRODUCT_WORDS_FILE, product_name_patterns, product_word_patterns, product_words_problem, read_product_names, read_product_words
from lib.names.names import BRAND_MODULE_PREFIX

from .files import FIXTURES_FOLDER, TESTS_FOLDER, read_text_or_empty, relative_name
from .findings import Finding
from .neutral_parts import brand_folders, brands_of
from .python_code import PYTHON_SUFFIX, comments_in, nodes_of, parse_text

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class BrandWord:
    """A line that names a brand: the file, the line counted from 1, the brand, and the product word or name that the line holds, empty for the brand's own name."""

    path: Path
    line: int
    brand: str
    product_word: str = ""


# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "brand_words"

# HELPERS ---------------------------------------------------------------- #


def brand_patterns(brands: Iterable[str]) -> Dict[str, "re.Pattern[str]"]:
    """Give, for each brand, the pattern of its name as a whole word in any case, not as the end of its own module's name."""
    prefix = re.escape(BRAND_MODULE_PREFIX)
    return {brand: re.compile(rf"(?<![a-z0-9])(?<!{prefix}){re.escape(brand)}(?![a-z0-9])", re.IGNORECASE) for brand in brands}


def named_brands(line: str, patterns: Dict[str, "re.Pattern[str]"]) -> List[str]:
    """List the brands that a line names."""
    return [brand for brand, pattern in patterns.items() if pattern.search(line)]


def product_word_matchers(product_words: Iterable[str]) -> Dict[str, "re.Pattern[str]"]:
    """Give, for each product word, its pattern."""
    return product_word_patterns(list(product_words))


def module_product_words(product_words: Dict[str, str]) -> Dict[str, str]:
    """Leave out of the product words each one that names a file, since a module's own files bear such names."""
    return {word: brand for word, brand in product_words.items() if "." not in word}


def described_files(files: Iterable[Path], root: Path) -> List[Path]:
    """Leave out the files under the tests folder of the root, and under a fixtures folder at any depth."""
    placed = [(Path(path), Path(path).relative_to(root).parts) for path in files]
    return [path for path, parts in placed if parts[0] != TESTS_FOLDER and FIXTURES_FOLDER not in parts]


def string_places(source: str) -> List[Tuple[str, int, int]]:
    """Give each string value of a Python source, parts of an f-string and docstrings included, with its first and last line, or none for a source that does not parse."""
    try:
        tree = parse_text(source)
    except (SyntaxError, ValueError):
        return []
    return [(node.value, node.lineno, node.end_lineno or node.lineno) for node in nodes_of(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)]


def name_lines(path: Path, text: str, pattern: "re.Pattern[str]") -> List[int]:
    """List the lines of a file's text that hold a product name: in Python only those where a string value or a comment holds it, since code of its own may give the name to something else."""
    lines = text.split("\n")
    if path.suffix != PYTHON_SUFFIX:
        return [number for number, line in enumerate(lines, start=1) if pattern.search(line)]
    found: Set[int] = set()
    for value, first, last in string_places(text) + comment_places(text):
        if pattern.search(value):
            found.update([number for number in range(first, last + 1) if pattern.search(lines[number - 1])] or [first])
    return sorted(found)


def _word_files(module_folders: Iterable[Path]) -> Iterator[Tuple[Path, str]]:
    """Give the path of each product words file that a brand's agent module may hold, with its brand."""
    for module in module_folders:
        if not Path(module).name.startswith(BRAND_MODULE_PREFIX):
            continue
        for brand_folder in brand_folders(module):
            yield brand_folder / PRODUCT_WORDS_FILE, brand_folder.name


def _listed_by_brand(module_folders: Iterable[Path], read: Callable[[Path], List[str]]) -> Dict[str, str]:
    """Give each text that `read` takes from the product words file of a brand's agent module, with its brand. A text listed by two brands keeps the first."""
    found: Dict[str, str] = {}
    for path, brand in _word_files(module_folders):
        for text in read(path):
            found.setdefault(text, brand)
    return found


def comment_places(source: str) -> List[Tuple[str, int, int]]:
    """Give each comment of a Python source with its line as first and last, or none for a source that cannot be read into tokens."""
    try:
        return [(comment, number, number) for number, comment in comments_in(source)]
    except (SyntaxError, tokenize.TokenError):
        return []


# CORE - PRODUCT WORDS ---------------------------------------------------------------- #


def product_words_of(module_folders: Iterable[Path]) -> Dict[str, str]:
    """Give each product word, with its brand, of each `features/<feature>/wiring/<brand>/product-words.json` of the modules whose folder name starts with the brand module prefix. A word listed by two brands keeps the first."""
    return _listed_by_brand(module_folders, read_product_words)


def product_names_of(module_folders: Iterable[Path]) -> Dict[str, str]:
    """Give each product name, such as a tool's or an event's, with its brand, from the files that `product_words_of` reads. A name listed by two brands keeps the first."""
    return _listed_by_brand(module_folders, read_product_names)


def product_word_file_problems(module_folders: Iterable[Path]) -> List[Tuple[Path, str]]:
    """Give each product words file that goes unused, in whole or in part, for its form, with why."""
    found = ((path, product_words_problem(path)) for path, _brand in _word_files(module_folders))
    return [(path, problem) for path, problem in found if problem]


def product_words_in(files: Iterable[Path], root: Path, product_words: Dict[str, str]) -> List[BrandWord]:
    """Give each line of the files that holds a product word, once for each word, among the files that `described_files` keeps."""
    matchers = product_word_matchers(product_words)
    found: List[BrandWord] = []
    for path in described_files(files, root) if matchers else ():
        for number, line in enumerate(read_text_or_empty(path).splitlines(), start=1):
            found.extend(BrandWord(path, number, product_words[word], word) for word, pattern in matchers.items() if pattern.search(line))
    return found


def product_names_in(files: Iterable[Path], root: Path, product_names: Dict[str, str]) -> List[BrandWord]:
    """Give each line of the files that holds a product name in its own case, once for each name, among the files that `described_files` keeps. In Python, only a string value or a comment counts."""
    patterns = product_name_patterns(list(product_names))
    found: List[BrandWord] = []
    for path in described_files(files, root) if patterns else ():
        text = read_text_or_empty(path)
        held = {name: pattern for name, pattern in patterns.items() if name in text and pattern.search(text)}
        found.extend(BrandWord(path, number, product_names[name], name) for name, pattern in held.items() for number in name_lines(path, text, pattern))
    return found


# CORE - BRAND WORDS ---------------------------------------------------------------- #


def brand_words_in(files: Iterable[Path], brands: Sequence[str]) -> List[BrandWord]:
    """Give each line of the files that names one of the brands, once for each brand it names."""
    patterns = brand_patterns(brands)
    if not patterns:
        return []
    found: List[BrandWord] = []
    for path in files:
        for number, line in enumerate(read_text_or_empty(path).splitlines(), start=1):
            found.extend(BrandWord(Path(path), number, brand) for brand in named_brands(line, patterns))
    return found


def brand_word_findings(files: Sequence[Path], folder: Path, modules: Sequence[Path], with_file_names: bool) -> List[Finding]:
    """Report each line of the files that names a brand, or holds a product word or a product name that a brand's agent module lists, and each file of such words that goes unused for its form. Product words that name a file count only when `with_file_names` says so."""
    unused = [
        Finding(AUDIT_NAME, relative_name(folder, path) if path.is_relative_to(folder) else path.as_posix(), 1, problem)
        for path, problem in product_word_file_problems(modules)
    ]
    listed = product_words_of(modules)
    words = listed if with_file_names else module_product_words(listed)
    found = brand_words_in(files, brands_of(modules)) + product_words_in(files, folder, words) + product_names_in(files, folder, product_names_of(modules))
    return unused + [
        Finding(AUDIT_NAME, relative_name(folder, word.path), word.line, f"names the product word {word.product_word} of the brand {word.brand}" if word.product_word else f"names the brand {word.brand}, in a part that names none")
        for word in found
    ]
