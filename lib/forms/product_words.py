"""The form of a brand's product words, `wiring/<brand>/product-words.json` of the brand's agent module, and the reading of one."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

from lib.forms.handed import is_text

# CONSTANTS ---------------------------------------------------------------- #

PRODUCT_WORDS_FILE = "product-words.json"
WORDS_KEY = "words"
# A space or a hyphen inside a word matches either.
WORD_SEPARATORS = " -"

# CORE - PRODUCT WORDS ---------------------------------------------------------------- #


def read_product_words(path: Path) -> List[str]:
    """Read the words of a product words file, giving an empty list for a missing file or one out of its form."""
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return []
    words = document.get(WORDS_KEY) if isinstance(document, dict) else None
    if not isinstance(words, list) or not all(is_text(word) for word in words):
        return []
    return [word.strip() for word in words]


def product_word_patterns(words: List[str]) -> Dict[str, "re.Pattern[str]"]:
    """Give, for each word, the pattern of it as a whole word in any case, with an optional plural `s`, a space or a hyphen inside it matching either."""
    separator = f"[{WORD_SEPARATORS}]"
    patterns: Dict[str, "re.Pattern[str]"] = {}
    for word in words:
        body = separator.join(re.escape(part) for part in re.split(separator, word))
        patterns[word] = re.compile(rf"\b{body}s?\b", re.IGNORECASE)
    return patterns
