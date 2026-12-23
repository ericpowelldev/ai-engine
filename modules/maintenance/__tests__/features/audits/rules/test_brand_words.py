"""Tests of the scan for brand words: the lines found in a module's neutral files, the whole-word match in any case, and the module-name exception."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.features.modules.module_code import import_module_file
from lib.forms.product_words import PRODUCT_WORDS_FILE
from lib.names.names import BRAND_MODULE_PREFIX

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

brand_words = import_module_file(RULES_FOLDER / "brand_words.py")
neutral_parts = import_module_file(RULES_FOLDER / "neutral_parts.py")

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"

# The files of a made-up module, each with a line that names the brand.
MODULE_FILES = (
    "README.md",
    "docs/notes.txt",
    "docs/__tests__/test_notes.py",
    "docs/__fixtures__/planted.md",
    f"{FEATURES_FOLDER_NAME}/till/{neutral_parts.WIRING_FOLDER}/shared/connector.py",
    f"{FEATURES_FOLDER_NAME}/till/{neutral_parts.WIRING_FOLDER}/{BRAND}/connector.py",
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
        neutral = neutral_parts.neutral_module_files(self.module, [BRAND])
        found = brand_words.brand_words_in(neutral, [BRAND])
        self.assertTrue(neutral)
        self.assertEqual(sorted((word.path.relative_to(self.module).as_posix(), word.line, word.brand) for word in found), sorted((path.relative_to(self.module).as_posix(), 1, BRAND) for path in neutral))
        self.assertEqual(brand_words.brand_words_in(neutral, []), [])

    def test_a_brand_is_found_as_a_whole_word_in_any_case_and_not_in_its_own_module_name(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "lines.md"
            lines = [f"{BRAND.upper()}_CONFIG_DIR", f"Write {BRAND.capitalize()}.md", f"modules/{BRAND_MODULE_PREFIX}{BRAND.upper()}", f"{BRAND}s and x{BRAND}"]
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            (Path(folder) / "binary.bin").write_bytes(b"\xff\xfe" + BRAND.encode())
            found = brand_words.brand_words_in([path, Path(folder) / "binary.bin", Path(folder) / "missing.md"], [BRAND])
        self.assertEqual([word.line for word in found], [1, 2])

    def test_the_product_words_are_read_from_the_wiring_of_each_brand_module_only(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            modules = Path(folder)
            for name, brand, words in ((f"{BRAND_MODULE_PREFIX}{BRAND}", BRAND, ["gadget"]), ("topic", "other", ["widget"]), (f"{BRAND_MODULE_PREFIX}{BRAND}2", BRAND, ["gadget"])):
                wiring = modules / name / FEATURES_FOLDER_NAME / "till" / neutral_parts.WIRING_FOLDER / brand
                wiring.mkdir(parents=True)
                (wiring / PRODUCT_WORDS_FILE).write_text(json.dumps({"words": words, "names": [f"Turn{word.capitalize()}" for word in words]}), encoding="utf-8")
            folders = sorted(modules.iterdir())
            words, names = brand_words.product_words_of(folders), brand_words.product_names_of(folders)
        self.assertEqual(words, {"gadget": BRAND})
        self.assertEqual(names, {"TurnGadget": BRAND})

    def test_a_product_words_file_out_of_its_form_is_named_with_why(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            modules = Path(folder)
            paths = []
            for name, text in ((f"{BRAND_MODULE_PREFIX}{BRAND}", "{broken"), (f"{BRAND_MODULE_PREFIX}{BRAND}2", json.dumps({"words": ["gadget"]})), ("topic", "{broken")):
                wiring = modules / name / FEATURES_FOLDER_NAME / "till" / neutral_parts.WIRING_FOLDER / BRAND
                wiring.mkdir(parents=True)
                paths.append(wiring / PRODUCT_WORDS_FILE)
                paths[-1].write_text(text, encoding="utf-8")
            found = brand_words.product_word_file_problems(sorted(modules.iterdir()))
        self.assertEqual([path for path, _problem in found], paths[:1])
        self.assertTrue(found[0][1])

    def test_a_product_word_is_found_outside_fixtures_and_the_tests_of_the_root(self) -> None:
        settings_file = "settings" + ".json"
        words = {"gadget": BRAND, settings_file: BRAND}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            lines = {"docs/a.md": f"A Gadget and a {settings_file}.", "lib/__tests__/b.md": "A gadget.", "__tests__/c.md": "A gadget.", "x/__fixtures__/d.md": "A gadget."}
            for relative, text in lines.items():
                (root / relative).parent.mkdir(parents=True, exist_ok=True)
                (root / relative).write_text(text + "\n", encoding="utf-8")
            found = brand_words.product_words_in([root / relative for relative in lines], root, words)
        self.assertEqual(sorted((word.path.relative_to(root).as_posix(), word.product_word, word.brand) for word in found), [("docs/a.md", "gadget", BRAND), ("docs/a.md", settings_file, BRAND), ("lib/__tests__/b.md", "gadget", BRAND)])

    def test_a_product_name_is_found_in_a_text_and_in_python_only_in_a_string_value_or_a_comment(self) -> None:
        source = [
            "# TurnGadget in a comment",
            "class TurnGadget:",
            '    """Turn it."""',
            "def turn(gadget: TurnGadget) -> TurnGadget:",
            '    return TurnGadget({"on": "TurnGadget|Other"})',
            'NOTE = f"""{TurnGadget}',
            'the TurnGadget event"""',
            'NAMES = ("TurnGadgets", "turngadget")',
        ]
        files = {
            "docs/a.md": "A line.\nThe `TurnGadget` event.\nTurnGadgets and turngadget.",
            "content/a.json": '{"on": "TurnGadget"}',
            "code/a.py": "\n".join(source),
            "code/broken.py": 'def turn(: "TurnGadget"',
            "__tests__/test_a.py": 'ON = "TurnGadget"',
            "x/__fixtures__/a.md": "TurnGadget",
        }
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for relative, text in files.items():
                (root / relative).parent.mkdir(parents=True, exist_ok=True)
                (root / relative).write_text(text, encoding="utf-8")
            paths = [root / relative for relative in files]
            found = [(word.path.relative_to(root).as_posix(), word.line, word.product_word, word.brand) for word in brand_words.product_names_in(paths, root, {"TurnGadget": BRAND})]
            self.assertEqual(brand_words.product_names_in(paths, root, {}), [])
        in_python = [entry for entry in found if entry[0] == "code/a.py"]
        self.assertEqual([entry for entry in found if entry not in in_python], [("docs/a.md", 2, "TurnGadget", BRAND), ("content/a.json", 1, "TurnGadget", BRAND)])
        self.assertIn(1, [entry[1] for entry in in_python])
        self.assertIn(5, [entry[1] for entry in in_python])
        self.assertIn(7, [entry[1] for entry in in_python])
        self.assertFalse({2, 4, 8} & {entry[1] for entry in in_python})

    def test_the_product_words_of_a_module_leave_out_the_names_of_files(self) -> None:
        self.assertEqual(brand_words.module_product_words({"agent": BRAND, "connector.py": BRAND}), {"agent": BRAND})


if __name__ == "__main__":
    unittest.main()
