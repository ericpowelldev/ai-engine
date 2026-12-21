"""The scan for brand words: each line of a text file that names a brand as a whole word, in any case. The name of a brand's own module, `agent-<brand>`, names no brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

from lib.audits.neutral_parts import neutral_module_files

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class BrandWord:
    """A line that names a brand: the file, the line counted from 1, and the brand."""

    path: Path
    line: int
    brand: str


# CONSTANTS ---------------------------------------------------------------- #

BRAND_MODULE_PREFIX = "agent-"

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


def neutral_brand_words(module: Path, brands: Sequence[str]) -> List[BrandWord]:
    """Give each line of a module's neutral files that names one of the brands."""
    return brand_words_in(neutral_module_files(module, brands), brands)
