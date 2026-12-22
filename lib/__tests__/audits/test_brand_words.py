"""Tests of the scan for brand words: the lines found in a module's neutral files, the whole-word match in any case, and the module-name exception."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lib.audits.brand_words import brand_words_in, neutral_brand_words, product_words_in, product_words_of
from lib.audits.neutral_parts import WIRING_FOLDER, neutral_module_files
from lib.forms.product_words import PRODUCT_WORDS_FILE
from lib.names.names import BRAND_MODULE_PREFIX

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

    def test_the_product_words_are_read_from_the_wiring_of_each_brand_module_only(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            modules = Path(folder)
            for name, brand, words in ((f"{BRAND_MODULE_PREFIX}{BRAND}", BRAND, ["gadget"]), ("topic", "other", ["widget"]), (f"{BRAND_MODULE_PREFIX}{BRAND}2", BRAND, ["gadget"])):
                wiring = modules / name / WIRING_FOLDER / brand
                wiring.mkdir(parents=True)
                (wiring / PRODUCT_WORDS_FILE).write_text(json.dumps({"words": words}), encoding="utf-8")
            found = product_words_of(sorted(modules.iterdir()))
        self.assertEqual(found, {"gadget": BRAND})

    def test_a_product_word_is_found_outside_tests_and_fixtures_and_not_in_a_settings_path(self) -> None:
        settings_file = "settings" + ".json"
        words = {"gadget": BRAND, settings_file: BRAND}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            lines = {"docs/a.md": f"A Gadget and a {settings_file}.", "docs/b.md": f"See {WIRING_FOLDER}/<brand>/{settings_file}.", "__tests__/c.md": "A gadget.", "x/__fixtures__/d.md": "A gadget."}
            for relative, text in lines.items():
                (root / relative).parent.mkdir(parents=True, exist_ok=True)
                (root / relative).write_text(text + "\n", encoding="utf-8")
            found = product_words_in([root / relative for relative in lines], root, words)
        self.assertEqual(sorted((word.path.relative_to(root).as_posix(), word.product_word, word.brand) for word in found), [("docs/a.md", "gadget", BRAND), ("docs/a.md", settings_file, BRAND)])

    def test_a_module_scan_finds_product_words_but_not_the_names_of_files(self) -> None:
        found = neutral_brand_words(self.module, [], {"agent": BRAND, "connector.py": BRAND})
        self.assertEqual(sorted({word.product_word for word in found}), ["agent"])
        self.assertTrue(all(word.brand == BRAND for word in found))


if __name__ == "__main__":
    unittest.main()
