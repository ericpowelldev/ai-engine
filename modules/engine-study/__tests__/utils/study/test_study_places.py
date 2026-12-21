"""Tests of the script `places`: the places of a study of a temporary profile on a temporary engine root, and its refusals."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, write_json, write_stock_profile, write_text
from baseline.file_names import ENGINE_VERSION_FILE_NAME, LOAD_ORDER_FILE_NAME, MODULE_FILE_NAME, PROFILE_FILE_NAME
from baseline.launching.variables import PROFILE_FOLDER_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = Path(__file__).resolve().parents[3] / "utils" / "study" / "study_places.py"

# HELPERS ---------------------------------------------------------------- #


def load_script():
    """Import the script by its path, writing no bytecode into the module's folder."""
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("engine_study_places", SCRIPT)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return loaded
    finally:
        sys.dont_write_bytecode = writes_bytecode


# VARIABLES ---------------------------------------------------------------- #

PLACES = load_script()

# CORE - TESTS ---------------------------------------------------------------- #


class StudyPlacesTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        self.home = root / "home"
        self.home.mkdir()
        self.engine = root / "engine"
        write_text(self.engine / PLACES.README_NAME, "# Engine\n")
        shutil.copy(ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME, self.engine / ENGINE_VERSION_FILE_NAME)
        self.bread = root / "modules" / "bread"
        write_json(self.bread / MODULE_FILE_NAME, {"name": "bread", "content_types": [{"name": "recipes", "path": "content/recipes", "validator": "utils/recipes/check.py"}]})
        write_text(self.bread / PLACES.README_NAME, "# bread\n")
        self.cake = root / "modules" / "cake"
        write_json(self.cake / MODULE_FILE_NAME, {"name": "cake"})
        write_stock_profile(self.engine, [("bread", str(self.bread))])
        self.profile = root / "profiles" / "bakery"
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "bakery"})
        write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": [{"name": "cake", "path": str(self.cake)}]})

    def run_places(self, argv: Sequence[str], environ: Dict[str, str]) -> Tuple[int, str, str]:
        """Run the script on the temporary engine root and give its exit code, its output, and its messages."""
        output, messages = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(messages):
            code = PLACES.main(list(argv), environ, str(self.engine))
        return code, output.getvalue(), messages.getvalue()

    def test_the_places_name_the_engine_the_profile_the_modules_and_the_content_types(self) -> None:
        code, output, _ = self.run_places([], {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(self.profile)})
        self.assertEqual(code, 0)
        lines = output.splitlines()
        self.assertIn(f"Engine README: {self.engine / PLACES.README_NAME}", lines)
        self.assertIn(f"Baseline README: {PLACES.NOTHING}", lines)
        self.assertIn(f"- bakery: {self.profile}", lines)
        self.assertIn(f"Project's profile: {PLACES.NOTHING}", lines)
        self.assertLess(lines.index("1. bread"), lines.index("2. cake"))
        self.assertIn(f"   README: {self.bread / PLACES.README_NAME}", lines)
        self.assertIn(f"   README: {PLACES.NOTHING}", lines)
        self.assertIn("- recipes: declared by bread, its content in a module at content/recipes", lines)

    def test_no_profile_and_a_folder_that_is_no_profile_are_refused(self) -> None:
        for argv in ([], ["--profile", str(self.home)]):
            with self.subTest(argv=argv):
                code, output, messages = self.run_places(argv, {"HOME": str(self.home)})
                self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
                self.assertTrue(messages.strip())


if __name__ == "__main__":
    unittest.main()
