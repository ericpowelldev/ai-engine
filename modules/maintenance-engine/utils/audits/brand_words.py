"""The audit `brand_words`: each line of a neutral part of the engine outside `modules/` that names a brand or holds a product word that a brand's agent module lists. The brands are the names of the folders for one brand in the modules' `wiring/`, and the neutral parts are those that `lib/audits/neutral_parts.py` lists: the engine's neutral folders, documents, and examples."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Sequence

from lib.audits.brand_words import BrandWord, brand_words_in, product_words_in, product_words_of
from lib.audits.findings import Finding
from lib.audits.inventory import relative_name
from lib.audits.neutral_parts import brands_of, neutral_engine_files
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
is_within = engine_files.is_within
module_folders = engine_files.module_folders

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "brand_words"

# HELPERS ---------------------------------------------------------------- #


def brand_words_of(root: Path, limits: Sequence[Path]) -> List[BrandWord]:
    """Give each line of the engine's neutral parts that names a brand, inside the limits."""
    modules = module_folders(root)
    brands = brands_of(modules)
    files = neutral_engine_files(root, brands)
    found = brand_words_in(files, brands) + product_words_in(files, root, product_words_of(modules))
    return [word for word in found if is_within(word.path, limits)]


def finding_text(word: BrandWord) -> str:
    """Say what a line names: a brand, or a product word of a brand."""
    if word.product_word:
        return f"names the product word {word.product_word} of the brand {word.brand}"
    return f"names the brand {word.brand} outside its wiring"


# CORE - BRAND WORDS ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each line of the engine's neutral parts that names a brand that a module wires for, or holds a product word that a brand's agent module lists."""
    return [Finding(AUDIT_NAME, relative_name(context.root, word.path), word.line, finding_text(word)) for word in brand_words_of(context.root, context.limits)]
