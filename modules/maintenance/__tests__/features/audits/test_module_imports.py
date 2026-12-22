"""Tests of which loader paths the audit `module_imports` takes for another module's code."""

# IMPORTS ---------------------------------------------------------------- #

import ast
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

MODULE_FOLDER = Path(__file__).resolve().parents[3]

module_imports = import_module_file(MODULE_FOLDER / "features" / "audits" / "module_imports.py")

# CONSTANTS ---------------------------------------------------------------- #

OTHERS = ("content", "other", "session")

# HELPERS ---------------------------------------------------------------- #


def names_other(source: str) -> bool:
    """Tell whether the loader call written in the source names another module."""
    return module_imports.names_other_module(ast.parse(source).body[0].value, OTHERS)


# CORE - TESTS ---------------------------------------------------------------- #


class OwnFoldersTest(unittest.TestCase):
    def test_an_own_folder_named_like_a_module_is_not_another_module(self) -> None:
        self.assertFalse(names_other('load(HERE / "content" / "session" / "notes.py")'))
        self.assertFalse(names_other('load(HERE / "features" / "session" / "notes.py")'))

    def test_a_path_into_a_module_of_that_name_is_still_one(self) -> None:
        self.assertTrue(names_other('load(ROOT / "modules" / "content" / "notes.py")'))
        self.assertTrue(names_other('load(HERE.parent / "other" / "notes.py")'))

    def test_the_module_content_is_told_from_an_own_content_folder(self) -> None:
        self.assertTrue(names_other("import_module_file(Path(__file__).resolve().parents[5] / 'content' / 'features' / 'skills' / 'x.py')"))
        self.assertTrue(names_other("import_module_file(f'{root}/content/features/skills/x.py')"))
        self.assertTrue(names_other("import_module_file(Path(root, 'content', 'features', 'x.py'))"))


if __name__ == "__main__":
    unittest.main()
