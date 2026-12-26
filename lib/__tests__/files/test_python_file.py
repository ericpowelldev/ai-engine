"""Tests of loading a Python file by its path: the module listed, no bytecode written, errors that name the file, and loading once."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from lib.__tests__.links import make_link
from lib.files.python_file import load_python_file, path_module_name

# CORE - PYTHON FILE TESTS ---------------------------------------------------------------- #


class LoadPythonFileTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()
        self.name = f"lib_files_test_{id(self)}"
        self.addCleanup(sys.modules.pop, self.name, None)

    def write(self, file_name: str, text: str) -> Path:
        """Write a Python file into the test's folder and return its path."""
        path = self.folder / file_name
        path.write_text(text, encoding="utf-8")
        return path

    def test_a_file_loads_as_a_module_listed_under_its_name(self) -> None:
        module = load_python_file(self.write("plain.py", "VALUE = 1\n"), self.name)
        self.assertEqual(module.VALUE, 1)
        self.assertIs(sys.modules[self.name], module)

    def test_a_data_class_in_the_file_loads(self) -> None:
        text = "from __future__ import annotations\nfrom dataclasses import dataclass\n\n@dataclass\nclass Point:\n    x: int\n"
        module = load_python_file(self.write("data.py", text), self.name)
        self.assertEqual(module.Point(2).x, 2)

    def test_no_bytecode_is_written_and_the_setting_is_restored(self) -> None:
        before = sys.dont_write_bytecode
        load_python_file(self.write("plain.py", "import sys\nSEEN = sys.dont_write_bytecode\n"), self.name)
        self.assertTrue(sys.modules[self.name].SEEN)
        self.assertEqual(sys.dont_write_bytecode, before)
        self.assertFalse((self.folder / "__pycache__").exists())

    def test_a_missing_file_raises_an_import_error_naming_it(self) -> None:
        path = self.folder / "absent.py"
        with self.assertRaises(ImportError) as raised:
            load_python_file(path, self.name)
        self.assertIn(str(path), str(raised.exception))

    def test_a_folder_raises_an_import_error(self) -> None:
        with self.assertRaises(ImportError):
            load_python_file(self.folder, self.name)

    def test_a_failing_file_raises_its_error_and_is_not_listed(self) -> None:
        with self.assertRaises(RuntimeError):
            load_python_file(self.write("broken.py", "raise RuntimeError('broken')\n"), self.name)
        self.assertNotIn(self.name, sys.modules)

    def test_each_load_runs_the_file_again_unless_once(self) -> None:
        path = self.write("plain.py", "VALUE = 1\n")
        first = load_python_file(path, self.name)
        self.assertIsNot(load_python_file(path, self.name), first)
        kept = load_python_file(path, self.name, once=True)
        self.assertIs(load_python_file(str(path), self.name, once=True), kept)

    def test_once_loads_again_when_the_name_came_from_another_path(self) -> None:
        first = load_python_file(self.write("first.py", "VALUE = 1\n"), self.name, once=True)
        second = load_python_file(self.write("second.py", "VALUE = 2\n"), self.name, once=True)
        self.assertIsNot(second, first)
        self.assertEqual(second.VALUE, 2)

    def write_in(self, folder_name: str, file_name: str, text: str) -> Path:
        """Write a Python file into a subfolder of the test's folder, unlist the name it loads under at cleanup, and return its path."""
        folder = self.folder / folder_name
        folder.mkdir(exist_ok=True)
        path = folder / file_name
        path.write_text(text, encoding="utf-8")
        self.addCleanup(sys.modules.pop, path_module_name(path), None)
        return path

    def test_two_files_of_one_bare_name_in_two_folders_load_as_two_modules(self) -> None:
        first = load_python_file(self.write_in("first", "gate.py", "VALUE = 1\n"), once=True)
        second = load_python_file(self.write_in("second", "gate.py", "VALUE = 2\n"), once=True)
        self.assertNotEqual(first.__name__, second.__name__)
        self.assertEqual((first.VALUE, second.VALUE), (1, 2))
        self.assertIs(sys.modules[first.__name__], first)
        self.assertIs(sys.modules[second.__name__], second)

    def test_a_file_with_no_name_loads_once_by_its_path_and_through_a_symlink(self) -> None:
        path = self.write_in("real", "gate.py", "VALUE = 1\n")
        link = self.folder / "link"
        make_link(path.parent, link)
        kept = load_python_file(path, once=True)
        self.assertEqual(kept.__name__, path_module_name(path))
        self.assertIs(load_python_file(path, once=True), kept)
        self.assertIs(load_python_file(link / "gate.py", once=True), kept)
        self.assertIsNot(load_python_file(path), kept)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
