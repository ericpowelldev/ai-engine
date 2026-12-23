"""Tests of the audit `file_name_literals`: a text that types a file name, a folder name, or a key of the names file is a finding, and a docstring, a plain word that stands for something else, the library, and the names file itself are not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

file_name_literals = import_module_file(RULES_FOLDER / "file_name_literals.py")
names_file = import_module_file(RULES_FOLDER / "names_file.py")

# CONSTANTS ---------------------------------------------------------------- #

NAMES = 'FIRST_FILE_NAME = "first.json"\nSECOND_FOLDER_NAME = "second"\nDEEP_PATH = f"{SECOND_FOLDER_NAME}/deep.json"\nCOMPUTED = FIRST_FILE_NAME + "x"\nTITLE_KEY = "title"\nTRAY_ORDER_KEY = "tray_order"\n'
CODE = '"""Reads first.json."""\n\n\ndef read(folder):\n    """Read first.json."""\n    return folder / "first.json", "other", "second", {"caption": 1}, "first.json5", "my-first.json"\n'

# CORE - TESTS ---------------------------------------------------------------- #


class FileNameLiteralsTest(unittest.TestCase):
    def test_the_values_are_the_names_and_paths_that_the_names_file_assigns_and_no_key(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            names = Path(temporary) / "names.py"
            names.write_text(NAMES, encoding="utf-8")
            self.assertEqual(names_file.file_name_values(names), {"first.json", "second", "second/deep.json"})
            self.assertEqual(names_file.file_name_values(Path(temporary) / "missing.py"), set())
            self.assertEqual(names_file.key_values(names), {"title", "tray_order"})
            names.write_text("".join(f"OWN_{key.upper()}_KEY = {key!r}\n" for key in names_file.COMMON_KEYS), encoding="utf-8")
            self.assertEqual(names_file.key_values(names), set())

    def test_a_literal_equal_to_a_name_is_found_and_a_docstring_another_text_and_the_names_file_are_not(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            names = folder / "names.py"
            names.write_text(NAMES, encoding="utf-8")
            (folder / "code.py").write_text(CODE, encoding="utf-8")
            findings = file_name_literals.file_name_literal_findings([names, folder / "code.py"], folder, names)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("code.py", 6)])
        self.assertIn("'first.json'", findings[0].message)

    def lines_of(self, code: str, place: str = "code.py") -> List[int]:
        """Give the lines of the findings of a code file beside the folder of the names file."""
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            names, path = folder / "baseline" / "names.py", folder / place
            for file, text in ((names, NAMES), (path, code)):
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(text, encoding="utf-8")
            return [finding.line for finding in file_name_literals.file_name_literal_findings([path], folder, names)]

    def test_a_plain_word_is_found_where_it_stands_for_a_folder(self) -> None:
        for typed in (
            'part == "second"',
            '"second" in path.parts',
            'folder.name in ("second", "other")',
            'entry.name != "second"',
            'path.startswith("second/")',
            'folder.with_name("second")',
            'folders.remove("second")',
            'SKIPPED_FOLDERS = {"second", "other"}',
            '[root / folder for folder in ("second", "other")]',
            'copy(target_folder="second")',
            'root.glob("second/*/deep.md")',
        ):
            self.assertEqual(self.lines_of(f"value = {typed}\n" if " = " not in typed else f"{typed}\n"), [1], typed)
        self.assertEqual(self.lines_of('def copy(root, folder="second"):\n    kind = "second"\n    return root / kind\n'), [1, 2])
        self.assertEqual(self.lines_of('def copy(path):\n    head, _, rest = path.partition("/")\n    own = path.parent.name\n    return own == "second" or head == "second"\n'), [4, 4])

    def test_a_key_is_found_where_it_is_used_as_one(self) -> None:
        for typed in ('data["title"]', 'data.get("title")', '{"title": 1}', '"title" in data', 'key == "title"', 'set(data) - {"title", "second"}', '{"order": "tray_order"}'):
            self.assertIn(1, self.lines_of(f"value = {typed}\n"), typed)

    def test_a_word_that_stands_for_something_else_is_not_found(self) -> None:
        for typed in ('mode == "second"', 'mode in ("second", "manual")', 'module.name == "second"', 'data.get("second")', 'say("title")', '"title of a page"', '"second/third"', 'url == "https://example.com/second/x"', '"second/oven.py"'):
            self.assertEqual(self.lines_of(f"value = {typed}\n"), [], typed)

    def test_a_plain_word_counts_only_as_a_part_of_a_path(self) -> None:
        for typed in ('folder / "second"', 'os.path.join(folder, "second")', 'folder.joinpath("second", "x")', 'f"{folder}/second/{name}"', 'f"second/{name}"'):
            self.assertEqual(self.lines_of(f"place = {typed}\n"), [1], typed)
        self.assertEqual(self.lines_of('KEPT_FOLDER_NAME = "second"\n'), [1])
        for typed in ('data["second"]', 'say("second")', 'f"{count}, second"', '["second", "third"]'):
            self.assertEqual(self.lines_of(f"value = {typed}\n"), [], typed)

    def test_a_file_name_inside_a_message_is_found_with_the_text_that_types_it(self) -> None:
        self.assertEqual(self.lines_of('say(f"{folder} has no first.json.")\n'), [1])

    def test_the_library_beside_the_names_files_folder_is_not_judged(self) -> None:
        self.assertEqual(self.lines_of('place = folder / "first.json"\n', "lib/code.py"), [])

    def test_without_a_names_file_nothing_is_found(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "code.py").write_text(CODE, encoding="utf-8")
            self.assertEqual(file_name_literals.file_name_literal_findings([folder / "code.py"], folder, folder / "missing.py"), [])


if __name__ == "__main__":
    unittest.main()
