"""Tests of the scan for brand words: the lines found in a module's neutral files, the whole-word match in any case, and the module-name exception."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from lib.audits.brand_words import BRAND_MODULE_PREFIX, brand_words_in, neutral_brand_words
from lib.audits.neutral_parts import WIRING_FOLDER, neutral_module_files

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"

# The files of a made-up module, each with a line that names the brand.
MODULE_FILES = (
    "README.md",
    "docs/notes.txt",
    "docs/__tests__/test_notes.py",
    "docs/__fixtures__/planted.md",
    f"{WIRING_FOLDER}/shared/connector.py",
    f"{WIRING_FOLDER}/{BRAND}/connector.py",
    "scratch/notes.md",
)

# CORE - TESTS ---------------------------------------------------------------- #


class BrandWordsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory()
        cls.module = Path(cls.temporary.name) / "module"
        for relative in MODULE_FILES:
            path = cls.module / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"The {BRAND} agent.\n", encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    def test_the_scan_finds_each_neutral_line_that_names_a_brand(self) -> None:
        found = neutral_brand_words(self.module, [BRAND])
        neutral = neutral_module_files(self.module, [BRAND])
        self.assertTrue(neutral)
        self.assertEqual(sorted((word.path.relative_to(self.module).as_posix(), word.line, word.brand) for word in found), sorted((path.relative_to(self.module).as_posix(), 1, BRAND) for path in neutral))
        self.assertEqual(neutral_brand_words(self.module, []), [])

    def test_a_brand_is_found_as_a_whole_word_in_any_case_and_not_in_its_own_module_name(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "lines.md"
            lines = [f"{BRAND.upper()}_CONFIG_DIR", f"Write {BRAND.capitalize()}.md", f"modules/{BRAND_MODULE_PREFIX}{BRAND.upper()}", f"{BRAND}s and x{BRAND}"]
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            (Path(folder) / "binary.bin").write_bytes(b"\xff\xfe" + BRAND.encode())
            found = brand_words_in([path, Path(folder) / "binary.bin", Path(folder) / "missing.md"], [BRAND])
        self.assertEqual([word.line for word in found], [1, 2])


if __name__ == "__main__":
    unittest.main()
