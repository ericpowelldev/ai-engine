"""Tests of what the audits read from Python code: imports with the files they reach, the path given to a loader of files, and the values of constants."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Set
from unittest import mock

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

python_code = import_module_file(RULES_FOLDER / "python_code.py")

# CONSTANTS ---------------------------------------------------------------- #

IMPORTS = """import importlib
import oven.tray as tray
from typing import TYPE_CHECKING
from ..shelf import jar, lid

if TYPE_CHECKING:
    from cellar import Cask
else:
    import cask

try:
    import newer
except ImportError:
    import older

PLACE = "pantry.box"


def late(name):
    import evening
    importlib.import_module(PLACE)
    importlib.import_module("garden." + name)
    importlib.import_module(f"yard{name}")
    importlib.import_module(name)
"""

# CORE - TESTS ---------------------------------------------------------------- #


class LibraryModuleTest(unittest.TestCase):
    def test_a_module_of_one_system_is_known_on_every_system_without_the_list_of_python(self) -> None:
        with mock.patch.object(python_code, "sys", mock.Mock(spec=["builtin_module_names"], builtin_module_names=sys.builtin_module_names)):
            for name, expected in (("winreg", True), ("fcntl", True), ("json", True), ("oven", False)):
                with self.subTest(name=name):
                    self.assertEqual(python_code.is_library_module(name), expected)


class ImportsTest(unittest.TestCase):
    def test_each_import_is_read_with_what_surrounds_it_and_a_call_by_what_it_states(self) -> None:
        found = {".".join(name.parts): name for name in python_code.imports_of(ast.parse(IMPORTS))}
        self.assertEqual(set(found), {"importlib", "oven.tray", "typing", "shelf", "cellar", "cask", "newer", "older", "evening", "pantry.box", "garden"})
        self.assertEqual((found["shelf"].level, found["shelf"].members), (2, ("jar", "lid")))
        self.assertEqual([name for name, item in found.items() if item.is_type_only], ["cellar"])
        self.assertEqual([name for name, item in found.items() if item.is_guarded], ["newer"])

    def test_an_import_reaches_a_file_a_package_and_a_member_that_is_a_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ("oven/bread.py", "oven/tins/__init__.py", "oven/racks/top.py", "shop/till.py"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text("", encoding="utf-8")
            file = root / "shop" / "till.py"

            def reached(name: python_code.ImportedName) -> Set[str]:
                """Give the files that an import of the till reaches, from the root."""
                return {path.relative_to(root).as_posix() for path in python_code.imported_files(name, file, [root]).values()}

            self.assertEqual(reached(python_code.ImportedName(1, ("oven", "bread"), 0, ("slice",))), {"oven/bread.py"})
            self.assertEqual(reached(python_code.ImportedName(1, ("oven", "tins"))), {"oven/tins/__init__.py"})
            self.assertEqual(reached(python_code.ImportedName(1, ("oven", "racks"), 0, ("top", "bottom"))), {"oven/racks/top.py"})
            self.assertEqual(reached(python_code.ImportedName(1, ("oven",), 2, ("bread",))), {"oven/bread.py"})
            self.assertEqual(reached(python_code.ImportedName(1, ("json",))), set())


class LoadedPathTest(unittest.TestCase):
    def test_the_pieces_of_a_loaded_path_come_in_order_and_through_a_constant(self) -> None:
        tree = ast.parse('PLACE = ROOT / "trays"\nload_python_file(PLACE / "bread.py")\nread(PLACE)\n')
        loads, reads = tree.body[1].value, tree.body[2].value
        pieces = python_code.loaded_path_pieces(loads, python_code.assigned_expressions(tree))
        self.assertEqual([piece.value if isinstance(piece, ast.Constant) else python_code.last_name(piece) for piece in pieces], ["ROOT", "trays", "bread.py"])
        self.assertEqual(python_code.loaded_path_pieces(reads, {}), [])


class ValuesTest(unittest.TestCase):
    def test_a_constant_has_the_value_it_states_and_a_name_given_twice_has_none(self) -> None:
        constants = python_code.named_constants(ast.parse('WAIT = 2 * 30\nLONG = WAIT + 5\nKEY: str = "wait"\nTWICE = 1\nTWICE = 2\nMADE = make()\n'))
        self.assertEqual(constants, {"WAIT": 60, "LONG": 65, "KEY": "wait"})

    def test_an_expression_that_states_nothing_has_no_value(self) -> None:
        for text in ("make()", "UNKNOWN", "None", '"a" * 2', "[made]"):
            self.assertIsNone(python_code.value_of(ast.parse(text).body[0].value, {}), text)


class FunctionLabelsTest(unittest.TestCase):
    def test_a_node_is_held_by_the_innermost_function_or_by_the_file(self) -> None:
        tree = ast.parse("one = 1\n\n\ndef outer():\n    two = 2\n\n    def inner():\n        three = 3\n")
        labels = python_code.function_labels(tree)
        held = {node.targets[0].id: labels[id(node)] for node in ast.walk(tree) if isinstance(node, ast.Assign)}
        self.assertIn("outer", held["two"])
        self.assertIn("inner", held["three"])
        self.assertNotIn("function", held["one"])


if __name__ == "__main__":
    unittest.main()
