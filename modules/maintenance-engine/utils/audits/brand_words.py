"""The audit `brand_words`: each line of a neutral part of the engine that names a brand. The brands are the names of the folders for one brand in the modules' `wiring/`, and the neutral parts are those that `lib/audits/neutral_parts.py` lists: the engine's neutral folders, documents, and examples, and each module's neutral files."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Sequence

from lib.audits.brand_words import BrandWord, brand_words_in, neutral_brand_words
from lib.audits.findings import Finding
from lib.audits.neutral_parts import brands_of, neutral_engine_files

from engine_context import EngineContext
from engine_files import is_within, module_folders, relative_name

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "brand_words"

# HELPERS ---------------------------------------------------------------- #


def brand_words_of(root: Path, limits: Sequence[Path]) -> List[BrandWord]:
    """Give each line of the engine's neutral parts that names a brand, inside the limits."""
    modules = module_folders(root)
    brands = brands_of(modules)
    found = [word for word in brand_words_in(neutral_engine_files(root, brands), brands) if is_within(word.path, limits)]
    found += [word for module in modules for word in neutral_brand_words(module, brands) if is_within(word.path, limits)]
    return found


# CORE - BRAND WORDS ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each line of the engine's neutral parts that names a brand that a module wires for."""
    return [
        Finding(AUDIT_NAME, relative_name(context.root, word.path), word.line, f"names the brand {word.brand} outside its wiring")
        for word in brand_words_of(context.root, context.limits)
    ]
