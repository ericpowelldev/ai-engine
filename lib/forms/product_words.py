"""The form of a brand's product words, `wiring/<brand>/product-words.json` of the brand's agent module, and the reading of one: the words of the product as people write them, and the names that its program reads, such as its tools and its events."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

from lib.forms.handed import is_text

# CONSTANTS ---------------------------------------------------------------- #

PRODUCT_WORDS_FILE = "product-words.json"
WORDS_KEY = "words"
NAMES_KEY = "names"
# A space or a hyphen inside a word matches either.
WORD_SEPARATORS = " -"

# HELPERS ---------------------------------------------------------------- #


def _texts_under(path: Path, key: str) -> List[str]:
    """Read the list of texts under a key of a product words file, giving an empty list for a missing file or a list out of its form."""
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return []
    texts = document.get(key) if isinstance(document, dict) else None
    if not isinstance(texts, list) or not all(is_text(text) for text in texts):
        return []
    return [text.strip() for text in texts]


# CORE - PRODUCT WORDS ---------------------------------------------------------------- #


def read_product_words(path: Path) -> List[str]:
    """Read the words of a product words file, giving an empty list for a missing file or one out of its form."""
    return _texts_under(path, WORDS_KEY)


def read_product_names(path: Path) -> List[str]:
    """Read the names of a product words file, giving an empty list for a missing file, or for one without names or with names out of their form."""
    return _texts_under(path, NAMES_KEY)


def product_words_problem(path: Path) -> Optional[str]:
    """Say why a product words file, or a list of one, goes unused, or None for a file in its form or a missing one."""
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        return f"cannot be read, so none of its words and names is searched for: {type(error).__name__}"
    if not isinstance(document, dict):
        return "holds no JSON object, so none of its words and names is searched for"
    for key, texts in document.items():
        if key not in (WORDS_KEY, NAMES_KEY):
            return f"holds the key {key}, which its form does not have, so what is under it is not searched for"
        if not isinstance(texts, list) or not all(is_text(text) for text in texts):
            return f"holds under {key} no list of texts, so nothing under it is searched for"
    return None


def product_word_patterns(words: List[str]) -> Dict[str, "re.Pattern[str]"]:
    """Give, for each word, the pattern of it as a whole word in any case, with an optional plural `s`, a space or a hyphen inside it matching either."""
    separator = f"[{WORD_SEPARATORS}]"
    patterns: Dict[str, "re.Pattern[str]"] = {}
    for word in words:
        body = separator.join(re.escape(part) for part in re.split(separator, word))
        patterns[word] = re.compile(rf"\b{body}s?\b", re.IGNORECASE)
    return patterns


def product_name_patterns(names: List[str]) -> Dict[str, "re.Pattern[str]"]:
    """Give, for each name, the pattern of it whole and in its own case."""
    return {name: re.compile(rf"(?<!\w){re.escape(name)}(?!\w)") for name in names}
