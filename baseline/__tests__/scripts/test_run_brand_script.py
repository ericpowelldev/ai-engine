"""Tests of starting a module's script whose path holds the brand placeholder: the brand from `--brand` or from the session, and each refusal."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import link_engine_parts, write_json, write_stock_profile, write_text
from baseline.file_names import ENGINE_VERSION_FILE_NAME, LIB_FOLDER_NAME, LOAD_ORDER_FILE_NAME, MODULE_FILE_NAME, PROFILE_FILE_NAME
from baseline.launching.variables import BRAND_VARIABLE
from baseline.modules.declaration import BRAND_PLACEHOLDER
from baseline.scripts.run import main
from baseline.scripts.script_output import START_FAILURE_EXIT_CODE
from lib.names.names import path_key
from lib.runs.runs import BRAND_OPTION

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
OTHER_BRAND = "brandy"

# Writes the folder the script is in and its arguments to the file its first argument names.
WITNESS_SCRIPT = """\
import os
import sys

with open(sys.argv[1], "w", encoding="utf-8") as output:
    output.write("\\n".join([os.path.basename(os.path.dirname(os.path.abspath(__file__))), *sys.argv[2:]]))
"""

# CORE - TESTS ---------------------------------------------------------------- #


class RunBrandScriptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temp = tempfile.TemporaryDirectory()
        cls.root = os.path.abspath(cls._temp.name)
        cls.home = os.path.join(cls.root, "home")
        os.makedirs(cls.home)
        cls.engine = os.path.join(cls.root, "engine")
        write_json(os.path.join(cls.engine, ENGINE_VERSION_FILE_NAME), {"version": "1.0.0"})
        write_stock_profile(Path(cls.engine))
        link_engine_parts(Path(cls.engine), [LIB_FOLDER_NAME])
        module = os.path.join(cls.root, "modules", "baker")
        cls.key = path_key(module)
        write_json(
            os.path.join(module, MODULE_FILE_NAME),
            {"name": "baker", "scripts": {"check": f"wiring/{BRAND_PLACEHOLDER}/check.py", "plain": "utils/plain/check.py"}},
        )
        for folder in (BRAND, OTHER_BRAND):
            write_text(os.path.join(module, "wiring", folder, "check.py"), WITNESS_SCRIPT)
        write_text(os.path.join(module, "utils", "plain", "check.py"), WITNESS_SCRIPT)
        write_text(os.path.join(cls.root, "outside", "check.py"), WITNESS_SCRIPT)
        os.symlink(os.path.join(cls.root, "outside"), os.path.join(module, "wiring", "brandz"))
        cls.profile = os.path.join(cls.root, "profiles", "bakery")
        write_json(os.path.join(cls.profile, PROFILE_FILE_NAME), {"brands": [BRAND]})
        write_json(os.path.join(cls.profile, LOAD_ORDER_FILE_NAME), {"modules": [{"path": "../../modules/baker"}]})

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temp.cleanup()

    def setUp(self) -> None:
        self._output = tempfile.TemporaryDirectory()
        self.addCleanup(self._output.cleanup)
        self.output = os.path.join(self._output.name, "output.txt")

    def environ(self, **variables: str) -> dict:
        """Give an environment with the temporary home, the machine's path, and the variables given."""
        return {"HOME": self.home, "PATH": os.environ.get("PATH", ""), **variables}

    def run_main(self, options: list, script_name: str, environ: dict) -> "tuple[int, str]":
        """Run the script's main for the module with the options given, giving its exit code and its error output."""
        error_output = io.StringIO()
        with contextlib.redirect_stderr(error_output):
            code = main(["--profile", self.profile, *options, self.key, script_name, self.output, "one"], environ, self.engine)
        return code, error_output.getvalue()

    def witnessed(self) -> list:
        """Read the folder of the script that ran and the arguments it was given."""
        return Path(self.output).read_text(encoding="utf-8").splitlines()

    def test_the_session_brand_fills_the_path(self) -> None:
        code, _ = self.run_main([], "check", self.environ(**{BRAND_VARIABLE: BRAND}))
        self.assertEqual(0, code)
        self.assertEqual([BRAND, "one"], self.witnessed())

    def test_the_brand_given_fills_the_path_in_place_of_the_session_brand(self) -> None:
        for environ in (self.environ(), self.environ(**{BRAND_VARIABLE: OTHER_BRAND})):
            with self.subTest(session_brand=environ.get(BRAND_VARIABLE)):
                code, _ = self.run_main([BRAND_OPTION, BRAND], "check", environ)
                self.assertEqual(0, code)
                self.assertEqual([BRAND, "one"], self.witnessed())

    def test_a_path_without_the_placeholder_needs_no_brand(self) -> None:
        code, _ = self.run_main([], "plain", self.environ())
        self.assertEqual(0, code)
        self.assertEqual(["plain", "one"], self.witnessed())

    def test_no_brand_known_is_refused_with_a_line_that_names_the_ways_to_give_one(self) -> None:
        for empty in (self.environ(), self.environ(**{BRAND_VARIABLE: ""})):
            with self.subTest(environ=empty):
                code, error_output = self.run_main([], "check", empty)
                self.assertEqual(START_FAILURE_EXIT_CODE, code)
                for part in (BRAND_PLACEHOLDER, BRAND_OPTION, BRAND_VARIABLE):
                    self.assertIn(part, error_output)
                self.assertFalse(os.path.exists(self.output))

    def test_each_refusal_of_a_filled_path_starts_nothing(self) -> None:
        cases = {
            "a brand that climbs out": [BRAND_OPTION, "../outside"],
            "a brand with a separator": [BRAND_OPTION, "brandx/../brandy"],
            "a brand that is no valid path name": [BRAND_OPTION, "Brand X"],
            "a filled path through a link out of the module": [BRAND_OPTION, "brandz"],
            "a filled path that is missing": [BRAND_OPTION, "brandq"],
        }
        for label, options in cases.items():
            with self.subTest(label):
                code, _ = self.run_main(options, "check", self.environ())
                self.assertEqual(START_FAILURE_EXIT_CODE, code)
                self.assertFalse(os.path.exists(self.output))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
