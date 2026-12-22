"""The sweep: only a module's wiring for one brand names that brand, the engine's documents and examples use no word of a brand's product, and no file of the engine's folders, documents, examples, and modules names a person.

The brands are data: the names of the folders of the modules' `wiring/`, other than the one for every brand. The name of a brand's own module, `agent-<brand>`, names no brand, so any file may state it.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from typing import Callable, Dict, Iterator, List, Sequence

from baseline.file_names import ENGINE_ROOT as BASE_ENGINE_ROOT, MODULES_FOLDER_NAME
from lib.audits.brand_words import BrandWord, brand_words_in, module_product_words, product_word_matchers, product_words_of
from lib.audits.inventory import FIXTURES_FOLDER, TESTS_FOLDER
from lib.audits.neutral_parts import ENGINE_DOCUMENTS, FEATURES_FOLDER, NEUTRAL_ENGINE_FOLDERS, WIRING_FOLDER, brands_of, neutral_engine_files, neutral_module_files

# TYPES ---------------------------------------------------------------- #

LineCheck = Callable[[str], bool]

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_ROOT = Path(BASE_ENGINE_ROOT)
MODULES_FOLDER = ENGINE_ROOT / MODULES_FOLDER_NAME
SKIPPED_FOLDER_NAMES = ("__pycache__",)

# The made-up home folder that the engine's tests use, which the engine's audit of machine paths allows too.
MADE_UP_HOME = re.compile(r"C:[\\/]+Users[\\/]+someone(?![\w.-])")
HOME_PATTERNS = (
    re.compile(r"/Users/"),
    re.compile(r"/home/[A-Za-z0-9._-]+"),
    re.compile(r"\b[A-Za-z]:\\Users\\", re.IGNORECASE),
)

# The domains kept for examples, which the engine's audit of personal data allows too.
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b")
RESERVED_DOMAINS = ("example.com", "example.net", "example.org")
RESERVED_TOP_LEVELS = ("example", "invalid", "localhost", "test")

# HELPERS ---------------------------------------------------------------- #


def matches(pattern: "re.Pattern[str]") -> LineCheck:
    """Turn a pattern into a check of a line."""
    return lambda line: bool(pattern.search(line))


def names_a_home_folder(line: str) -> bool:
    """Tell whether a line holds the path of a home folder other than the made-up one."""
    line = MADE_UP_HOME.sub("", line)
    return any(pattern.search(line) for pattern in HOME_PATTERNS)


def is_reserved_domain(domain: str) -> bool:
    """Tell whether a domain is kept for examples: one of the reserved domains, under one, or under a reserved top level."""
    lowered = domain.lower()
    return lowered.rsplit(".", 1)[-1] in RESERVED_TOP_LEVELS or any(lowered == name or lowered.endswith(f".{name}") for name in RESERVED_DOMAINS)


def names_an_address(line: str) -> bool:
    """Tell whether a line holds an address of mail at a domain that is not kept for examples."""
    return any(not is_reserved_domain(domain) for domain in EMAIL_PATTERN.findall(line))


def product_word_checks(product_words: Dict[str, str]) -> Dict[str, LineCheck]:
    """Turn the product words into checks of a line, keyed by word."""
    return {word: matches(pattern) for word, pattern in product_word_matchers(product_words).items()}


PERSONAL_CHECKS: Dict[str, LineCheck] = {"a home folder": names_a_home_folder, "an email address": names_an_address}


def module_folders() -> List[Path]:
    """List the folders of the engine's modules, in name order, leaving out caches and hidden folders."""
    return sorted(path for path in MODULES_FOLDER.iterdir() if path.is_dir() and path.name not in SKIPPED_FOLDER_NAMES and not path.name.startswith("."))


def files_of(place: Path, skipped: Sequence[str], with_hidden: bool = False) -> Iterator[Path]:
    """Give a file, or each file under a folder, leaving out the skipped folders, and hidden folders unless asked for."""
    if place.is_file():
        yield place
        return
    for path in sorted(place.rglob("*")):
        folders = path.relative_to(place).parts[:-1]
        if path.is_file() and not any(part in skipped or (part.startswith(".") and not with_hidden) for part in folders):
            yield path


def text_of(path: Path) -> str:
    """Read a file as text, giving an empty text for one that is not text."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def findings_in(text: str, checks: Dict[str, LineCheck], place: str) -> List[str]:
    """List each line of a text that a check finds, as `<place>:<line>: <what the check finds>`."""
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        found += [f"{place}:{number}: {what}" for what, check in checks.items() if check(line)]
    return found


def scan_files(files: Sequence[Path], checks: Dict[str, LineCheck]) -> List[str]:
    """Scan each file of the engine with the checks."""
    found: List[str] = []
    for path in files:
        found += findings_in(text_of(path), checks, path.relative_to(ENGINE_ROOT).as_posix())
    return found


def scan(places: Sequence[Path], checks: Dict[str, LineCheck], skipped: Sequence[str] = SKIPPED_FOLDER_NAMES) -> List[str]:
    """Scan every file of the places with the checks."""
    return scan_files([path for place in places for path in files_of(place, skipped)], checks)


def write_text_file(path: Path, text: str) -> None:
    """Write a text file of one line, creating the folders above it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")


def brand_lines(words: Sequence[BrandWord]) -> List[str]:
    """List each line that names a brand as `<place>:<line>: the brand <brand>`."""
    return [f"{word.path.relative_to(ENGINE_ROOT).as_posix()}:{word.line}: the brand {word.brand}" for word in words]


# CORE - ENGINE NEUTRALITY TESTS ---------------------------------------------------------------- #


class EngineIsNeutralTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.modules = module_folders()
        cls.brands = brands_of(cls.modules)
        # The words of each brand's product, as the brands' agent modules list them, which no neutral part states. A module's own files bear names like `settings.json`, which are no product word inside a module.
        cls.product_words = product_words_of(cls.modules)
        cls.product_word_checks = product_word_checks(cls.product_words)
        cls.module_product_word_checks = product_word_checks(module_product_words(cls.product_words))

    def test_the_modules_wire_for_a_brand(self) -> None:
        self.assertTrue(self.modules)
        self.assertTrue(self.brands)

    def test_the_neutral_folders_documents_and_examples_name_no_brand_no_product_word_and_no_person(self) -> None:
        self.assertTrue(all((ENGINE_ROOT / name).is_dir() for name in NEUTRAL_ENGINE_FOLDERS))
        self.assertTrue(all((ENGINE_ROOT / name).exists() for name in ENGINE_DOCUMENTS))
        files = neutral_engine_files(ENGINE_ROOT, self.brands)
        self.assertEqual([], brand_lines(brand_words_in(files, self.brands)))
        described = [path for path in files if path.relative_to(ENGINE_ROOT).parts[0] not in (FIXTURES_FOLDER, TESTS_FOLDER)]
        self.assertEqual([], scan_files(described, {**self.product_word_checks, **PERSONAL_CHECKS}))

    def test_each_module_outside_its_brand_wiring_names_no_brand_and_no_product_word(self) -> None:
        files = [path for module in self.modules for path in neutral_module_files(module, self.brands)]
        self.assertEqual([], brand_lines(brand_words_in(files, self.brands)))
        described = [path for path in files if FIXTURES_FOLDER not in path.parts and TESTS_FOLDER not in path.parts]
        self.assertEqual([], scan_files(described, self.module_product_word_checks))

    def test_no_file_of_a_module_names_a_person(self) -> None:
        self.assertEqual([], scan(self.modules, PERSONAL_CHECKS))

    def test_the_checks_find_what_they_name_and_leave_what_is_allowed(self) -> None:
        product_checks = product_word_checks({"gadget": "brandx", "side car": "brandx", "settings.json": "brandx"})
        self.assertEqual(2, len(findings_in("Each Gadget and side-car", product_checks, "a")))
        self.assertTrue(findings_in("C:\\Users\\" + "pat", PERSONAL_CHECKS, "a"))
        self.assertTrue(findings_in("/" + "home/pat/notes", PERSONAL_CHECKS, "a"))
        self.assertEqual([], findings_in("C:/Users/someone and C:\\Users\\someone", PERSONAL_CHECKS, "a"))
        self.assertTrue(findings_in("mail pat" + "@" + "mail.co", PERSONAL_CHECKS, "a"))
        self.assertEqual([], findings_in("mail pat" + "@" + "example.invalid or pat" + "@" + "docs.example.org", PERSONAL_CHECKS, "a"))
        self.assertTrue(findings_in("the agent's settings.json", product_checks, "a"))
        self.assertEqual([], findings_in("each module's `content/settings/<brand>.json`", product_checks, "a"))

    def test_the_brand_scans_find_a_brand_in_the_engines_root_files_documents_and_in_a_modules_neutral_files(self) -> None:
        brand = "brandx"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            module = root / MODULES_FOLDER_NAME / "topic"
            write_text_file(root / "docs" / "guide.md", f"The {brand} agent.")
            write_text_file(root / "examples" / "project" / ".profile" / "notes.md", f"{brand.upper()}_CONFIG_DIR")
            write_text_file(root / "examples" / MODULES_FOLDER_NAME / "topic" / FEATURES_FOLDER / "till" / WIRING_FOLDER / brand / "README.md", f"The {brand} agent.")
            write_text_file(root / "docs" / WIRING_FOLDER / brand / "README.md", f"The {brand} agent.")
            write_text_file(root / "lib" / WIRING_FOLDER / brand / "code.py", f"# The {brand} agent.")
            write_text_file(root / "version-forms.json", f"The {brand} agent.")
            write_text_file(root / MODULES_FOLDER_NAME / "README.md", f"modules/agent-{brand}")
            write_text_file(module / "docs" / "notes.md", f"Write {brand.capitalize()}.md")
            write_text_file(module / "notes.md", f"The {brand} agent.")
            write_text_file(module / FEATURES_FOLDER / "till" / WIRING_FOLDER / "README.md", f"The {brand} agent.")
            write_text_file(module / FEATURES_FOLDER / "till" / WIRING_FOLDER / brand / "README.md", f"The {brand} agent.")
            write_text_file(module / "docs" / WIRING_FOLDER / brand / "README.md", f"The {brand} agent.")
            write_text_file(module / "content" / WIRING_FOLDER / brand / "README.md", f"The {brand} agent.")
            write_text_file(module / "name.md", f"modules/agent-{brand}")
            in_documents = [word.path.relative_to(root).as_posix() for word in brand_words_in(neutral_engine_files(root, [brand]), [brand])]
            in_module = [word.path.relative_to(module).as_posix() for word in brand_words_in(neutral_module_files(module, [brand]), [brand])]
        self.assertEqual(sorted(in_documents), ["docs/guide.md", "docs/wiring/brandx/README.md", "examples/project/.profile/notes.md", "lib/wiring/brandx/code.py", "version-forms.json"])
        self.assertEqual(sorted(in_module), ["content/wiring/brandx/README.md", "docs/notes.md", "docs/wiring/brandx/README.md", "features/till/wiring/README.md", "notes.md"])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
