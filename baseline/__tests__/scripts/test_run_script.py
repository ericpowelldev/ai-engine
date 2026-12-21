"""Tests of starting a module's script by its entry's name and the script's name: finding the module, the script's path, the Python and the shell, and each refusal."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import link_engine_parts, write_json, write_stock_profile, write_text
from baseline.file_names import ENGINE_VERSION_FILE_NAME, LIB_FOLDER_NAME, LOAD_ORDER_FILE_NAME, MODULE_FILE_NAME, PLACES_FILE_NAME, PROFILE_FILE_NAME, WIRING_LOG_FILE_NAME
from baseline.launching.variables import (
    BRAND_VARIABLE,
    ENTRY_NAME_VARIABLE,
    LAUNCHED_WIRED_FOLDER_VARIABLE,
    PROFILE_FOLDER_VARIABLE,
    PROJECT_PROFILE_FOLDER_VARIABLE,
    WIRED_FOLDER_VARIABLE,
)
from baseline.scripts.run import main
from baseline.scripts.script_output import START_FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.wired_folder.places import places_of
from lib.names.names import path_key
from lib.files.files import render_json_object
from lib.runs.runs import WIRED_OPTION

# CONSTANTS ---------------------------------------------------------------- #

PYTHON_SCRIPT = f"""\
import json
import os
import sys

from lib.names.names import is_valid_path_name

PROFILE_FOLDER_VARIABLE = {PROFILE_FOLDER_VARIABLE!r}
PROJECT_PROFILE_FOLDER_VARIABLE = {PROJECT_PROFILE_FOLDER_VARIABLE!r}
WIRED_FOLDER_VARIABLE = {WIRED_FOLDER_VARIABLE!r}
BRAND_VARIABLE = {BRAND_VARIABLE!r}
LAUNCHED_WIRED_FOLDER_VARIABLE = {LAUNCHED_WIRED_FOLDER_VARIABLE!r}
ENTRY_NAME_VARIABLE = {ENTRY_NAME_VARIABLE!r}
""" + """
with open(sys.argv[1], "w", encoding="utf-8") as output:
    json.dump({
        "arguments": sys.argv[2:],
        "python_path": os.environ["PYTHONPATH"],
        "executable": sys.executable,
        "lib": is_valid_path_name("a"),
        "profile": os.environ.get(PROFILE_FOLDER_VARIABLE),
        "project_profile": os.environ.get(PROJECT_PROFILE_FOLDER_VARIABLE),
        "wired": os.environ.get(WIRED_FOLDER_VARIABLE),
        "brand": os.environ.get(BRAND_VARIABLE),
        "launched": os.environ.get(LAUNCHED_WIRED_FOLDER_VARIABLE),
        "entry_name": os.environ.get(ENTRY_NAME_VARIABLE),
    }, output)
sys.exit(int(os.environ.get("TEST_EXIT_CODE", "0")))
"""

SHELL_SCRIPT = """\
printf '%s\\n' "$PYTHONPATH" "$@" > "$1"
"""

# CORE - RUN SCRIPT TESTS ---------------------------------------------------------------- #


class RunScriptTest(unittest.TestCase):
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
        cls.module = os.path.join(cls.root, "modules", "baker")
        cls.key = path_key(cls.module)
        write_json(
            os.path.join(cls.module, MODULE_FILE_NAME),
            {
                "name": "baker",
                "scripts": {
                    "branded": "utils/{brand}/echo.py",
                    "echo": "utils/echo/echo.py",
                    "escape": "utils/escape.py",
                    "gone": "utils/gone.py",
                    "notes": "utils/notes.txt",
                    "shell": "utils/echo/echo.sh",
                },
            },
        )
        write_text(os.path.join(cls.module, "utils", "echo", "echo.py"), PYTHON_SCRIPT)
        write_text(os.path.join(cls.module, "utils", "brandx", "echo.py"), PYTHON_SCRIPT)
        write_text(os.path.join(cls.module, "utils", "echo", "echo.sh"), SHELL_SCRIPT)
        write_text(os.path.join(cls.module, "utils", "notes.txt"), "notes")
        write_text(os.path.join(cls.root, "outside.py"), PYTHON_SCRIPT)
        os.symlink(os.path.join(cls.root, "outside.py"), os.path.join(cls.module, "utils", "escape.py"))
        cls.profile = os.path.join(cls.root, "profiles", "bakery")
        write_json(os.path.join(cls.profile, PROFILE_FILE_NAME), {"brands": ["brandx"]})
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

    def run_main(self, argv: list, environ: dict) -> int:
        """Run the script's main with the temporary engine root, keeping its error output quiet."""
        with contextlib.redirect_stderr(io.StringIO()):
            return main(argv, environ, self.engine)

    def written(self) -> dict:
        """Read what the Python script wrote."""
        return json.loads(Path(self.output).read_text(encoding="utf-8"))

    def test_a_python_script_starts_with_the_engine_python_the_engine_root_on_the_path_and_the_arguments(self) -> None:
        code = self.run_main(["--profile", self.profile, self.key, "echo", self.output, "--flag", "value"], self.environ(PYTHONPATH="elsewhere"))
        self.assertEqual(0, code)
        written = self.written()
        self.assertEqual(["--flag", "value"], written["arguments"])
        self.assertEqual(os.pathsep.join([self.engine, "elsewhere"]), written["python_path"])
        self.assertEqual(os.path.realpath(sys.executable), os.path.realpath(written["executable"]))
        self.assertTrue(written["lib"])

    def test_a_shell_script_starts_with_bash(self) -> None:
        code = self.run_main(["--profile", self.profile, self.key, "shell", self.output, "one"], self.environ())
        self.assertEqual(0, code)
        self.assertEqual([self.engine, self.output, "one"], Path(self.output).read_text(encoding="utf-8").splitlines())

    def test_the_script_exit_code_is_given_back(self) -> None:
        self.assertEqual(3, self.run_main(["--profile", self.profile, self.key, "echo", self.output], self.environ(TEST_EXIT_CODE="3")))

    def test_the_profile_given_reaches_the_script_in_the_session_variables_in_place_of_the_session_profile(self) -> None:
        relative_profile = os.path.relpath(self.profile)
        environ = self.environ(**{PROFILE_FOLDER_VARIABLE: self.home, PROJECT_PROFILE_FOLDER_VARIABLE: self.home})
        self.assertEqual(0, self.run_main(["--profile", relative_profile, self.key, "echo", self.output], environ))
        written = self.written()
        self.assertEqual(self.profile, written["profile"])
        self.assertIsNone(written["project_profile"])

    def test_without_a_profile_given_the_session_variables_reach_the_script_as_they_are(self) -> None:
        environ = self.environ(**{PROFILE_FOLDER_VARIABLE: self.profile, PROJECT_PROFILE_FOLDER_VARIABLE: ""})
        self.assertEqual(0, self.run_main([self.key, "echo", self.output], environ))
        self.assertEqual((self.profile, ""), (self.written()["profile"], self.written()["project_profile"]))

    def test_the_session_profile_finds_the_module(self) -> None:
        environ = self.environ(**{PROFILE_FOLDER_VARIABLE: self.profile, PROJECT_PROFILE_FOLDER_VARIABLE: ""})
        self.assertEqual(0, self.run_main([self.key, "echo", self.output], environ))
        self.assertEqual([], self.written()["arguments"])

    def test_the_places_file_of_the_session_wired_folder_finds_the_module(self) -> None:
        wired = os.path.join(self._output.name, "wired")
        places = places_of(Path(self.profile), Path(self.engine), {self.key: Path(self.module)})
        write_text(os.path.join(wired, "places.json"), render_json_object(places.to_dict()))
        environ = self.environ(**{WIRED_FOLDER_VARIABLE: wired, PROFILE_FOLDER_VARIABLE: os.path.join(self.root, "no-profile")})
        self.assertEqual(0, self.run_main([self.key, "echo", self.output], environ))

    def test_the_script_reads_the_entry_name_it_was_started_under_in_place_of_the_session_one(self) -> None:
        wired = self.wired_folder("wired")
        environ = self.environ(**{ENTRY_NAME_VARIABLE: "stale"})
        self.assertEqual(0, self.run_main([WIRED_OPTION, wired, self.key, "branded", self.output], environ))
        self.assertEqual(self.key, self.written()["entry_name"])
        self.assertEqual(0, self.run_main(["--profile", self.profile, self.key, "echo", self.output], environ))
        self.assertEqual(self.key, self.written()["entry_name"])

    def wired_folder(self, name: str, brand: str = "brandx", project: str = "") -> str:
        """Write a wired folder with a places file that loads the module under its module key and a wiring's log that names the brand."""
        wired = os.path.join(self._output.name, name)
        places = places_of(Path(self.profile), Path(self.engine), {self.key: Path(self.module)}, Path(project) if project else None)
        write_text(os.path.join(wired, PLACES_FILE_NAME), render_json_object(places.to_dict()))
        write_json(os.path.join(wired, WIRING_LOG_FILE_NAME), {"brand": brand})
        return wired

    def test_a_wired_folder_given_sets_the_session_with_no_session_variables(self) -> None:
        wired = self.wired_folder("wired", project="/shop")
        self.assertEqual(0, self.run_main([WIRED_OPTION, wired, self.key, "branded", self.output], self.environ()))
        written = self.written()
        self.assertEqual((written["profile"], written["project_profile"], written["wired"], written["brand"]), (self.profile, "/shop", wired, "brandx"))
        self.assertIsNone(written["launched"])

    def test_a_wired_folder_given_wins_over_the_session_variables_and_leaves_the_launched_wired_folder(self) -> None:
        wired = self.wired_folder("wired")
        other = self.wired_folder("other", brand="brandy")
        environ = self.environ(**{WIRED_FOLDER_VARIABLE: other, PROFILE_FOLDER_VARIABLE: self.home, PROJECT_PROFILE_FOLDER_VARIABLE: "/elsewhere", BRAND_VARIABLE: "brandy", LAUNCHED_WIRED_FOLDER_VARIABLE: other})
        self.assertEqual(0, self.run_main([WIRED_OPTION, wired, self.key, "branded", self.output], environ))
        written = self.written()
        self.assertEqual((written["profile"], written["project_profile"], written["wired"], written["brand"], written["launched"]), (self.profile, None, wired, "brandx", other))

    def test_unusable_arguments_give_the_start_failure_code(self) -> None:
        for argv in (["--profile"], [WIRED_OPTION, self.home, "--brand", "brandx", self.key, "echo"]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit) as raised:
                self.run_main(argv, self.environ())
            self.assertEqual(START_FAILURE_EXIT_CODE, raised.exception.code)

    def test_each_refusal_starts_nothing_and_gives_the_start_failure_code(self) -> None:
        self.assertNotEqual(USAGE_EXIT_CODE, START_FAILURE_EXIT_CODE)
        cases = {
            "an entry that no loaded module has": (["--profile", self.profile, "pastry", "echo"], self.environ()),
            "a script that the module does not name": (["--profile", self.profile, self.key, "bake"], self.environ()),
            "a script that leads outside the module": (["--profile", self.profile, self.key, "escape", self.output], self.environ()),
            "a script that is missing": (["--profile", self.profile, self.key, "gone"], self.environ()),
            "a file that is no script": (["--profile", self.profile, self.key, "notes"], self.environ()),
            "a folder that is no profile": (["--profile", self.home, self.key, "echo", self.output], self.environ()),
            "no profile at all": ([self.key, "echo", self.output], self.environ()),
            "a wired folder without places": ([self.key, "echo", self.output], self.environ(**{WIRED_FOLDER_VARIABLE: self.home})),
            "a wired folder given without places": ([WIRED_OPTION, self.home, self.key, "echo", self.output], self.environ()),
            "a wired folder given whose log names no brand": ([WIRED_OPTION, self.wired_folder("nameless", brand=""), self.key, "echo", self.output], self.environ()),
            "a wired folder given that does not load the module": ([WIRED_OPTION, self.wired_folder("loaded"), "pastry", "echo", self.output], self.environ()),
        }
        for label, (argv, environ) in cases.items():
            with self.subTest(label):
                self.assertEqual(START_FAILURE_EXIT_CODE, self.run_main(argv, environ))
                self.assertFalse(os.path.exists(self.output))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
