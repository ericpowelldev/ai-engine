"""Tests of the engine's file names and root."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline import file_names

# CORE - FILE NAMES TESTS ---------------------------------------------------------------- #


class EngineRootTest(unittest.TestCase):
    def test_root_is_absolute_and_holds_the_baseline(self) -> None:
        self.assertTrue(os.path.isabs(file_names.ENGINE_ROOT))
        self.assertTrue(os.path.isfile(os.path.join(file_names.ENGINE_ROOT, "baseline", "file_names.py")))

    def test_a_relative_file_path_gives_an_absolute_root(self) -> None:
        relative = os.path.relpath(file_names.__file__)
        self.assertEqual(file_names.engine_root_of(relative), file_names.ENGINE_ROOT)

    def test_a_symlinked_root_stays_as_it_is(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "engine"
            root.mkdir()
            os.symlink(Path(file_names.__file__).parent, root / "baseline")
            stated = str(root / "baseline" / "file_names.py")
            self.assertEqual(file_names.engine_root_of(stated), str(root))
            self.assertNotEqual(file_names.engine_root_of(stated), file_names.ENGINE_ROOT)

    def test_derived_folders_are_inside_the_root(self) -> None:
        self.assertEqual(os.path.dirname(os.path.dirname(file_names.STOCK_PROFILE_FOLDER)), file_names.ENGINE_ROOT)
        self.assertEqual(os.path.dirname(file_names.ENGINE_LOCAL_FOLDER), file_names.ENGINE_ROOT)


class NamesTest(unittest.TestCase):
    def test_file_names_are_plain_names(self) -> None:
        names = [value for key, value in vars(file_names).items() if key.endswith("_NAME")]
        self.assertTrue(names)
        for name in names:
            self.assertEqual(os.path.basename(name), name)

    def test_file_names_are_distinct_within_a_profile(self) -> None:
        names = [file_names.PROFILE_FILE_NAME, file_names.LOAD_ORDER_FILE_NAME, file_names.MODULE_CONFIG_FILE_NAME]
        self.assertEqual(len(set(names)), len(names))


if __name__ == "__main__":
    unittest.main()
