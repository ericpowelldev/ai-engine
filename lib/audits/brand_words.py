"""The scan for brand words: each line of a text file that names a brand as a whole word, in any case, or holds a product word that a brand's agent module lists. The name of a brand's own module, `agent-<brand>`, names no brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

from lib.audits.inventory import FIXTURES_FOLDER, TESTS_FOLDER
from lib.audits.neutral_parts import SHARED_WIRING_FOLDER, WIRING_FOLDER, neutral_module_files
from lib.forms.product_words import PRODUCT_WORDS_FILE, product_word_patterns, read_product_words
from lib.names.names import BRAND_MODULE_PREFIX

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class BrandWord:
    """A line that names a brand: the file, the line counted from 1, and the brand."""

    path: Path
    line: int
    brand: str
    product_word: str = ""


# CONSTANTS ---------------------------------------------------------------- #

# The path of a module's agent settings document, which is no product word.
SETTINGS_PATH_ALLOWANCE = f"(?<!{WIRING_FOLDER}/<brand>/)"

# HELPERS ---------------------------------------------------------------- #


def _read_text(path: Path) -> str:
    """Read a file as text, giving an empty text for one that cannot be read or is not text."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def brand_patterns(brands: Iterable[str]) -> Dict[str, "re.Pattern[str]"]:
    """Give, for each brand, the pattern of its name as a whole word in any case, not as the end of its own module's name."""
    prefix = re.escape(BRAND_MODULE_PREFIX)
    return {brand: re.compile(rf"(?<![a-z0-9])(?<!{prefix}){re.escape(brand)}(?![a-z0-9])", re.IGNORECASE) for brand in brands}


def named_brands(line: str, patterns: Dict[str, "re.Pattern[str]"]) -> List[str]:
    """List the brands that a line names."""
    return [brand for brand, pattern in patterns.items() if pattern.search(line)]


def product_word_matchers(product_words: Iterable[str]) -> Dict[str, "re.Pattern[str]"]:
    """Give, for each product word, its pattern, which leaves out the word when it ends the path of a module's agent settings document."""
    return {word: re.compile(SETTINGS_PATH_ALLOWANCE + pattern.pattern, pattern.flags) for word, pattern in product_word_patterns(list(product_words)).items()}


def module_product_words(product_words: Dict[str, str]) -> Dict[str, str]:
    """Leave out of the product words each one that names a file, since a module's own files bear such names."""
    return {word: brand for word, brand in product_words.items() if "." not in word}


# CORE - PRODUCT WORDS ---------------------------------------------------------------- #


def product_words_of(module_folders: Iterable[Path]) -> Dict[str, str]:
    """Give each product word, with its brand, of each `wiring/<brand>/product-words.json` of the modules whose folder name starts with the brand module prefix. A word listed by two brands keeps the first."""
    found: Dict[str, str] = {}
    for module in module_folders:
        wiring = Path(module) / WIRING_FOLDER
        if not Path(module).name.startswith(BRAND_MODULE_PREFIX) or not wiring.is_dir():
            continue
        for brand_folder in sorted(entry for entry in wiring.iterdir() if entry.is_dir() and entry.name != SHARED_WIRING_FOLDER):
            for word in read_product_words(brand_folder / PRODUCT_WORDS_FILE):
                found.setdefault(word, brand_folder.name)
    return found


def product_words_in(files: Iterable[Path], root: Path, product_words: Dict[str, str]) -> List[BrandWord]:
    """Give each line of the files that holds a product word, once for each word, leaving out the files under a tests or fixtures folder of the root."""
    matchers = product_word_matchers(product_words)
    found: List[BrandWord] = []
    for path in files:
        relative = Path(path).relative_to(root).parts
        if not matchers or TESTS_FOLDER in relative or FIXTURES_FOLDER in relative:
            continue
        for number, line in enumerate(_read_text(path).splitlines(), start=1):
            found.extend(BrandWord(Path(path), number, product_words[word], word) for word, pattern in matchers.items() if pattern.search(line))
    return found


# CORE - BRAND WORDS ---------------------------------------------------------------- #


def brand_words_in(files: Iterable[Path], brands: Sequence[str]) -> List[BrandWord]:
    """Give each line of the files that names one of the brands, once for each brand it names."""
    patterns = brand_patterns(brands)
    if not patterns:
        return []
    found: List[BrandWord] = []
    for path in files:
        for number, line in enumerate(_read_text(path).splitlines(), start=1):
            found.extend(BrandWord(Path(path), number, brand) for brand in named_brands(line, patterns))
    return found


def neutral_brand_words(module: Path, brands: Sequence[str], product_words: Optional[Dict[str, str]] = None) -> List[BrandWord]:
    """Give each line of a module's neutral files that names one of the brands, and each that holds one of the product words, tests and fixtures left out for those."""
    files = neutral_module_files(module, brands)
    return brand_words_in(files, brands) + product_words_in(files, module, module_product_words(product_words or {}))
