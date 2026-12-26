"""Tests of starting a module's script by the module's path and the script's name: the forms of the path, the script's path, the Python, the module's folder that the script receives, the brand that fills a path, and each refusal."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.__tests__.engine_test_helpers import link_engine_parts, profile_parts, write_json, write_stock_profile, write_text
from baseline.file_names import ENGINE_VERSION_FILE_NAME, LIB_FOLDER_NAME, LOCAL_FOLDER_NAME, MODULE_FILE_NAME, MODULES_FOLDER_NAME, PLACES_PATH, PROFILE_FILE_NAME, WIRING_LOG_PATH
from baseline.features.launching.variables import (
    BRAND_VARIABLE,
    LAUNCHED_WIRED_FOLDER_VARIABLE,
    MODULE_FOLDER_VARIABLE,
    PROFILE_FOLDER_VARIABLE,
    PROJECT_PROFILE_FOLDER_VARIABLE,
    WIRED_FOLDER_VARIABLE,
    session_environment,
)
from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import BRAND_PLACEHOLDER
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX
from baseline.features.profiles.resolve import resolve_profile_envs
from baseline.features.entry.scripts.run import main
from baseline.features.entry.script_output import START_FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.wired_folder.places import places_of
from lib.__tests__.links import make_link
from lib.files.files import render_json_object
from lib.names.names import path_key
from lib.runs.runs import BRAND_OPTION, WIRED_OPTION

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
MODULE_FOLDER_VARIABLE = {MODULE_FOLDER_VARIABLE!r}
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
        "module_folder": os.environ.get(MODULE_FOLDER_VARIABLE),
        "environment": dict(os.environ),
    }, output)
sys.exit(int(os.environ.get("TEST_EXIT_CODE", "0")))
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
        cls.module = os.path.join(cls.engine, MODULES_FOLDER_NAME, "baker")
        write_json(
            os.path.join(cls.module, MODULE_FILE_NAME),
            {
                "name": "baker",
                "scripts": {
                    "branded": "tools/{brand}/echo.py",
                    "echo": "tools/echo/echo.py",
                    "escape": "tools/away/echo.py",
                    "gone": "tools/gone.py",
                    "notes": "tools/notes.txt",
                    "shell": "tools/echo/echo.sh",
                },
            },
        )
        write_text(os.path.join(cls.module, "tools", "echo", "echo.py"), PYTHON_SCRIPT)
        write_text(os.path.join(cls.module, "tools", "brandx", "echo.py"), PYTHON_SCRIPT)
        write_text(os.path.join(cls.module, "tools", "echo", "echo.sh"), "echo\n")
        write_text(os.path.join(cls.module, "tools", "notes.txt"), "notes")
        write_text(os.path.join(cls.root, "outside", "echo.py"), PYTHON_SCRIPT)
        make_link(os.path.join(cls.root, "outside"), os.path.join(cls.module, "tools", "away"))
        cls.profile = os.path.join(cls.root, "profiles", "bakery")
        write_json(os.path.join(cls.profile, PROFILE_FILE_NAME), {})
        cls.engine_path = f"{ENGINE_PATH_PREFIX}{MODULES_FOLDER_NAME}/baker"
        cls.relative_path = os.path.join("engine", MODULES_FOLDER_NAME, "baker")
        cls.link = os.path.join(cls.root, "baker-link")
        make_link(cls.module, cls.link)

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

    def run_main(self, argv: list, environ: dict, cwd: Optional[str] = None) -> int:
        """Run the script's main with the temporary engine root and the current folder given, keeping its error output quiet."""
        with contextlib.redirect_stderr(io.StringIO()):
            return main(argv, environ, self.engine, cwd)

    def written(self) -> dict:
        """Read what the Python script wrote."""
        return json.loads(Path(self.output).read_text(encoding="utf-8"))

    def wired_folder(self, name: str, brand: str = "brandx", project: str = "") -> str:
        """Write a wired folder with a places file that loads the module under its key and a wiring's log that names the brand."""
        wired = os.path.join(self._output.name, name)
        places = places_of(Path(self.profile), Path(self.engine), {path_key(self.module): Path(self.module)}, Path(project) if project else None)
        write_text(os.path.join(wired, PLACES_PATH), render_json_object(places.to_dict()))
        write_json(os.path.join(wired, WIRING_LOG_PATH), {"brand": brand})
        return wired

    def test_a_python_script_starts_with_the_engine_python_the_engine_root_on_the_path_and_the_arguments(self) -> None:
        code = self.run_main(["--profile", self.profile, self.module, "echo", self.output, "--flag", "value"], self.environ(PYTHONPATH="elsewhere"))
        self.assertEqual(0, code)
        written = self.written()
        self.assertEqual(["--flag", "value"], written["arguments"])
        self.assertEqual(os.pathsep.join([self.engine, "elsewhere"]), written["python_path"])
        self.assertEqual(os.path.realpath(sys.executable), os.path.realpath(written["executable"]))
        self.assertTrue(written["lib"])

    def test_the_engine_form_a_relative_path_and_an_absolute_path_start_the_same_script(self) -> None:
        for module_path in (self.engine_path, self.relative_path, self.module):
            with self.subTest(module_path=module_path):
                self.assertEqual(0, self.run_main([module_path, "echo", self.output], self.environ(), cwd=self.root))
                self.assertEqual(os.path.realpath(self.module), self.written()["module_folder"])

    def test_the_script_receives_the_real_folder_of_its_module_in_place_of_the_session_one(self) -> None:
        environ = self.environ(**{MODULE_FOLDER_VARIABLE: "stale"})
        self.assertEqual(0, self.run_main([self.link, "echo", self.output], environ))
        self.assertEqual(os.path.realpath(self.module), self.written()["module_folder"])
        self.assertEqual(path_key(self.module), path_key(self.written()["module_folder"]))

    def test_a_shell_script_is_a_start_failure(self) -> None:
        code = self.run_main([self.module, "shell", self.output, "one"], self.environ())
        self.assertEqual(START_FAILURE_EXIT_CODE, code)
        self.assertFalse(os.path.exists(self.output))

    def test_the_script_exit_code_is_given_back(self) -> None:
        self.assertEqual(3, self.run_main([self.module, "echo", self.output], self.environ(TEST_EXIT_CODE="3")))

    def test_the_profile_given_reaches_the_script_in_the_session_variables_in_place_of_the_session_profile(self) -> None:
        # From the profile's own parent, since no relative path joins two drives of Windows
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(os.path.dirname(self.profile))
        relative_profile = os.path.basename(self.profile)
        environ = self.environ(**{PROFILE_FOLDER_VARIABLE: self.home, PROJECT_PROFILE_FOLDER_VARIABLE: self.home})
        self.assertEqual(0, self.run_main(["--profile", relative_profile, self.module, "echo", self.output], environ))
        written = self.written()
        self.assertEqual(os.path.abspath(relative_profile), written["profile"])
        self.assertIsNone(written["project_profile"])

    def test_without_a_profile_given_the_session_variables_reach_the_script_as_they_are(self) -> None:
        environ = self.environ(**{PROFILE_FOLDER_VARIABLE: self.profile, PROJECT_PROFILE_FOLDER_VARIABLE: ""})
        self.assertEqual(0, self.run_main([self.module, "echo", self.output], environ))
        self.assertEqual((self.profile, ""), (self.written()["profile"], self.written()["project_profile"]))

    def test_a_module_the_profile_does_not_load_and_a_run_with_no_profile_both_start_the_script(self) -> None:
        for environ in (self.environ(**{PROFILE_FOLDER_VARIABLE: self.profile}), self.environ()):
            with self.subTest(environ=environ):
                self.assertEqual(0, self.run_main([self.module, "echo", self.output], environ))

    def test_a_wired_folder_given_refuses_a_module_that_its_places_do_not_list(self) -> None:
        wired = self.wired_folder("wired")
        places = places_of(Path(self.profile), Path(self.engine), {})
        write_text(os.path.join(wired, PLACES_PATH), render_json_object(places.to_dict()))
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = main([WIRED_OPTION, wired, self.module, "echo", self.output], self.environ(), self.engine, None)
        self.assertEqual(START_FAILURE_EXIT_CODE, code)
        self.assertIn(self.module, errors.getvalue())
        self.assertFalse(os.path.exists(self.output))

    def test_a_wired_folder_given_sets_the_session_with_no_session_variables(self) -> None:
        shop = os.path.abspath("/shop")
        wired = self.wired_folder("wired", project=shop)
        self.assertEqual(0, self.run_main([WIRED_OPTION, wired, self.module, "branded", self.output], self.environ()))
        written = self.written()
        self.assertEqual((written["profile"], written["project_profile"], written["wired"], written["brand"]), (self.profile, shop, wired, "brandx"))
        self.assertIsNone(written["launched"])

    def test_a_wired_folder_given_wins_over_the_session_variables_and_leaves_the_launched_wired_folder(self) -> None:
        wired = self.wired_folder("wired")
        other = self.wired_folder("other", brand="brandy")
        environ = self.environ(**{WIRED_FOLDER_VARIABLE: other, PROFILE_FOLDER_VARIABLE: self.home, PROJECT_PROFILE_FOLDER_VARIABLE: "/elsewhere", BRAND_VARIABLE: "brandy", LAUNCHED_WIRED_FOLDER_VARIABLE: other})
        self.assertEqual(0, self.run_main([WIRED_OPTION, wired, self.module, "branded", self.output], environ))
        written = self.written()
        self.assertEqual((written["profile"], written["project_profile"], written["wired"], written["brand"], written["launched"]), (self.profile, None, wired, "brandx", other))

    def test_a_file_of_a_scripts_folder_starts_by_its_path_after_the_names_of_the_module(self) -> None:
        for relative in ("content/skills/bake/scripts/plain.py", "features/oven/scripts/deep/plain.py"):
            write_text(os.path.join(self.module, relative), WITNESS_SCRIPT)
            with self.subTest(relative=relative):
                self.assertEqual(0, self.run_main([self.module, relative, self.output, "one"], self.environ()))
                self.assertEqual([Path(relative).parent.name, "one"], Path(self.output).read_text(encoding="utf-8").splitlines())
        named = os.path.join(self._output.name, "named")
        write_json(os.path.join(named, MODULE_FILE_NAME), {"scripts": {"scripts/plain.py": "first/plain.py"}})
        for folder in ("first", "scripts"):
            write_text(os.path.join(named, folder, "plain.py"), WITNESS_SCRIPT)
        self.assertEqual(0, self.run_main([named, "scripts/plain.py", self.output], self.environ()))
        self.assertEqual("first", Path(self.output).read_text(encoding="utf-8"))

    def test_a_script_of_a_feature_that_the_profile_turns_off_does_not_start_and_the_message_names_the_feature(self) -> None:
        module = os.path.join(self._output.name, "shop")
        paths = {"pull": "features/update/scripts/pull.py", "bake": "features/oven/scripts/bake.py", "weigh": "content/skills/weigh/scripts/weigh.py"}
        write_json(os.path.join(module, MODULE_FILE_NAME), {"name": "shop", "features": {"update": True, "oven": True}, "scripts": paths})
        for path in paths.values():
            write_text(os.path.join(module, path), WITNESS_SCRIPT)
        profile = os.path.join(self._output.name, "shop-profile")
        write_json(os.path.join(profile, PROFILE_FILE_NAME), profile_parts([{"path": module, "options": {"features": {"update": False}}}]))
        for script in ("pull", paths["pull"]):
            errors = io.StringIO()
            with self.subTest(script=script), contextlib.redirect_stderr(errors):
                self.assertEqual(START_FAILURE_EXIT_CODE, main(["--profile", profile, module, script, self.output], self.environ(), self.engine, None))
                self.assertIn("feature update, which is off", errors.getvalue())
                self.assertFalse(os.path.exists(self.output))
        for argv in (["--profile", profile, module, "bake"], ["--profile", profile, module, "weigh"], ["--profile", self.profile, module, "pull"], [module, "pull"]):
            with self.subTest(argv=argv):
                self.assertEqual(0, self.run_main([*argv, self.output], self.environ()))

    def test_a_path_that_is_no_python_file_of_a_scripts_folder_of_the_module_starts_nothing(self) -> None:
        scripts = os.path.join(self.module, "features", "links", "scripts")
        write_text(os.path.join(self.module, "features", "links", "code.py"), PYTHON_SCRIPT)
        write_text(os.path.join(scripts, "notes.sh"), "echo\n")
        write_text(os.path.join(self.root, "scripts", "outside.py"), PYTHON_SCRIPT)
        for name, target in (("code.py", os.path.join(self.module, "features", "links", "code.py")), ("away.py", os.path.join(self.root, "scripts", "outside.py"))):
            if not os.path.lexists(os.path.join(scripts, name)):
                make_link(target, os.path.join(scripts, name))
        inside = "features/links/scripts"
        refused = ("features/links/code.py", f"{inside}/notes.sh", f"{inside}/gone.py", f"{inside}/code.py", f"{inside}/away.py", f"{inside}/../scripts/away.py", "../../../scripts/outside.py", os.path.join(self.root, "scripts", "outside.py"))
        for relative in refused:
            with self.subTest(relative=relative):
                self.assertEqual(START_FAILURE_EXIT_CODE, self.run_main([self.module, relative, self.output], self.environ()))
                self.assertFalse(os.path.exists(self.output))

    def envs_profile(self, envs: dict, secrets: Optional[dict] = None) -> str:
        """Write a profile of its own with an env file that states the values given, and give its folder."""
        folder = os.path.join(self._output.name, "envs-profile")
        write_json(os.path.join(folder, PROFILE_FILE_NAME), {})
        write_json(os.path.join(folder, LOCAL_FOLDER_NAME, "env.json"), {"envs": envs, "secrets": secrets or {}})
        return folder

    def test_a_script_receives_every_env_of_the_profile_secrets_included(self) -> None:
        folder = self.envs_profile({"REGION": "south"}, {"KEY": "abc"})
        self.assertEqual(0, self.run_main(["--profile", folder, self.module, "echo", self.output], self.environ()))
        environment = self.written()["environment"]
        self.assertEqual(("south", "abc"), (environment["REGION"], environment["KEY"]))

    def test_no_env_replaces_a_variable_of_the_machine_or_of_the_session(self) -> None:
        folder = self.envs_profile({"PATH": "/replaced", "HOME": "/replaced", PROFILE_FOLDER_VARIABLE: "/replaced", "KEPT": "yes"})
        environ = self.environ()
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = main(["--profile", folder, self.module, "echo", self.output], environ, self.engine, None)
        self.assertEqual(0, code)
        environment = self.written()["environment"]
        self.assertEqual((environ["PATH"], environ["HOME"]), (environment["PATH"], environment["HOME"]))
        self.assertEqual(folder, environment[PROFILE_FOLDER_VARIABLE])
        self.assertEqual("yes", environment["KEPT"])
        for name in ("PATH", "HOME", PROFILE_FOLDER_VARIABLE):
            self.assertIn(f"env {name} ", stderr.getvalue())

    def test_an_env_with_no_value_takes_the_real_environment_variable(self) -> None:
        folder = self.envs_profile({"TOKEN": ""})
        self.assertEqual(0, self.run_main(["--profile", folder, self.module, "echo", self.output], self.environ(TOKEN="from the environment")))
        self.assertEqual("from the environment", self.written()["environment"]["TOKEN"])

    def test_a_resolving_inside_the_script_reads_no_env_of_a_file_as_one_of_the_machine(self) -> None:
        folder = self.envs_profile({"REGION": "south", "TOKEN": ""})
        self.assertEqual(0, self.run_main(["--profile", folder, self.module, "echo", self.output], self.environ(TOKEN="from the environment")))
        environment = self.written()["environment"]
        inner = self.envs_profile({"REGION": None, "TOKEN": None})
        envs = resolve_profile_envs(inner, None, self.engine, self.home, Issues(), environ=environment)
        self.assertEqual((None, "from the environment"), (envs.value_of("REGION"), envs.value_of("TOKEN")))
        launched = session_environment(environment, {})
        self.assertEqual((None, "from the environment"), (launched.get("REGION"), launched.get("TOKEN")))

    def test_a_second_wired_folder_in_either_spelling_starts_nothing(self) -> None:
        wired = self.wired_folder("wired")
        for repeat in ([WIRED_OPTION, wired], [f"{WIRED_OPTION}={wired}"]):
            with self.subTest(repeat=repeat), self.assertRaises(SystemExit) as raised:
                self.run_main([WIRED_OPTION, wired, *repeat, self.module, "echo", self.output], self.environ())
            self.assertEqual(START_FAILURE_EXIT_CODE, raised.exception.code)
        self.assertFalse(os.path.exists(self.output))

    def test_an_option_of_the_script_named_as_the_wired_folder_one_reaches_the_script(self) -> None:
        wired = self.wired_folder("wired")
        self.assertEqual(0, self.run_main([WIRED_OPTION, wired, self.module, "echo", self.output, WIRED_OPTION, "x", f"{WIRED_OPTION}=y"], self.environ()))
        self.assertEqual(self.written()["arguments"][-3:], [WIRED_OPTION, "x", f"{WIRED_OPTION}=y"])

    def test_unusable_arguments_give_the_start_failure_code(self) -> None:
        for argv in (["--profile"], [WIRED_OPTION, self.home, "--brand", "brandx", self.module, "echo"]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit) as raised:
                self.run_main(argv, self.environ())
            self.assertEqual(START_FAILURE_EXIT_CODE, raised.exception.code)

    def test_a_module_json_that_cannot_be_used_is_refused_with_its_reason(self) -> None:
        broken = os.path.join(self._output.name, "broken")
        write_json(os.path.join(broken, MODULE_FILE_NAME), {"name": "broken", "options": []})
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = main([broken, "echo", self.output], self.environ(), self.engine, None)
        self.assertEqual(START_FAILURE_EXIT_CODE, code)
        self.assertIn("options must be an object", errors.getvalue())

    def test_each_refusal_starts_nothing_and_gives_the_start_failure_code(self) -> None:
        self.assertNotEqual(USAGE_EXIT_CODE, START_FAILURE_EXIT_CODE)
        cases = {
            "a path that reaches no folder": ([os.path.join(self.root, "nowhere"), "echo", self.output], self.environ()),
            "a folder that holds no module.json": ([self.home, "echo", self.output], self.environ()),
            "a script that the module does not name": ([self.module, "bake"], self.environ()),
            "a script that leads outside the module": ([self.module, "escape", self.output], self.environ()),
            "a script that is missing": ([self.module, "gone"], self.environ()),
            "a file that is no script": ([self.module, "notes"], self.environ()),
            "a wired folder given without places": ([WIRED_OPTION, self.home, self.module, "echo", self.output], self.environ()),
            "a wired folder given whose log names no brand": ([WIRED_OPTION, self.wired_folder("nameless", brand=""), self.module, "echo", self.output], self.environ()),
        }
        for label, (argv, environ) in cases.items():
            with self.subTest(label):
                self.assertEqual(START_FAILURE_EXIT_CODE, self.run_main(argv, environ))
                self.assertFalse(os.path.exists(self.output))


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
        cls.module = module
        write_json(
            os.path.join(module, MODULE_FILE_NAME),
            {"name": "baker", "scripts": {"check": f"wiring/{BRAND_PLACEHOLDER}/check.py", "plain": "tools/plain/check.py"}},
        )
        for folder in (BRAND, OTHER_BRAND):
            write_text(os.path.join(module, "wiring", folder, "check.py"), WITNESS_SCRIPT)
        write_text(os.path.join(module, "tools", "plain", "check.py"), WITNESS_SCRIPT)
        write_text(os.path.join(cls.root, "outside", "check.py"), WITNESS_SCRIPT)
        make_link(os.path.join(cls.root, "outside"), os.path.join(module, "wiring", "brandz"))
        cls.profile = os.path.join(cls.root, "profiles", "bakery")
        write_json(os.path.join(cls.profile, PROFILE_FILE_NAME), profile_parts([{"path": "../../modules/baker"}]))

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
            code = main(["--profile", self.profile, *options, self.module, script_name, self.output, "one"], environ, self.engine)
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
