"""Tests of launching, in a temporary engine root and a temporary home: the session's variables, the pickup of a project's profile, wiring at every start, and starting the program of the launch facts, once for real with a fake program."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from typing import List, Mapping, Optional

from baseline.__tests__.engine_test_helpers import refuse_windows_shell, write_json, write_program
from baseline.file_names import LAUNCH_FACTS_FILE_NAME, LOCAL_FOLDER_NAME, MODULE_CONFIG_FILE_NAME, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME
from baseline.launching.path_entry import MAC, WINDOWS, Machine
from baseline.launching.variables import (
    BRAND_VARIABLE,
    ENGINE_ROOT_VARIABLE,
    LAUNCHED_WIRED_FOLDER_VARIABLE,
    PROFILE_FOLDER_VARIABLE,
    PROJECT_PROFILE_FOLDER_VARIABLE,
    WIRED_FOLDER_VARIABLE,
)
from baseline.profiles.known import add_known_profile
from baseline.scripts import launch
from baseline.scripts.__tests__.temporary_engine_case import BRAND, BRAND_WITHOUT_FACTS, FIXTURE_FACTS, TemporaryEngineTestCase

# CONSTANTS ---------------------------------------------------------------- #

# A fake agent: writes its environment as JSON to the file named by its first argument.
FAKE_AGENT = '#!{python}\nimport json, os, sys\nopen(sys.argv[1], "w").write(json.dumps(dict(os.environ)))\n'

PLAIN_ENV = "BAKERY_SITE"
SECRET_ENV = "BAKERY_KEY"
SECRET_VALUE = "secret-value-5f1c"

# HELPERS ---------------------------------------------------------------- #


def write_envs(profile: Path, envs: dict, secret_envs: Optional[List[str]] = None, local: bool = False) -> None:
    """Write a profile's shared or `.local/` module config holding only envs."""
    folder = profile / LOCAL_FOLDER_NAME if local else profile
    data = {"envs": envs} if secret_envs is None else {"envs": envs, "secret_envs": secret_envs}
    write_json(folder / MODULE_CONFIG_FILE_NAME, data)


def files_holding(folder: Path, text: str) -> List[str]:
    """List the files under a folder whose bytes hold a text."""
    needle = text.encode("utf-8")
    return [str(path) for path in folder.rglob("*") if path.is_file() and needle in path.read_bytes()]


# CORE - LAUNCH TESTS ---------------------------------------------------------------- #

class LaunchTest(TemporaryEngineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.profile = self.make_profile(self.base / "profiles" / "bakery", {"name": "bakery", "brands": [BRAND]})
        self.project = self.base / "projects" / "shop"
        self.project_profile = self.make_profile(self.project / PROJECT_PROFILE_FOLDER_NAME, {"name": "shop"})
        self.started: List[tuple] = []

    def start(self, program: str, arguments: List[str], environment: Mapping[str, str]) -> None:
        """Note the start in place of replacing the process."""
        self.started.append((program, arguments, dict(environment)))

    def launch(self, brand: str = BRAND, cwd: Optional[Path] = None, environ: Optional[dict] = None, agent_arguments=("--resume", "x y")) -> tuple:
        """Launch the profile with the noting start, and give the exit code and what was printed on stderr."""
        stderr = io.StringIO()
        argv = ["--profile", str(self.profile), "--brand", brand, "--", *agent_arguments]
        with contextlib.redirect_stderr(stderr):
            code = launch.main(
                argv,
                environ=dict(os.environ) if environ is None else environ,
                cwd=str(cwd or self.base),
                engine_root=str(self.engine),
                machine=self.machine(),
                start_program=self.start,
            )
        return code, stderr.getvalue()

    def test_it_wires_and_starts_the_program_with_the_agent_arguments_and_the_session_variables(self) -> None:
        stale = dict(os.environ, **{PROJECT_PROFILE_FOLDER_VARIABLE: "/an/earlier/session"})
        code, stderr = self.launch(environ=stale)
        self.assertEqual((code, stderr), (0, ""))
        wired = self.wired_folder(self.profile, "bakery")
        self.assertTrue((wired / LAUNCH_FACTS_FILE_NAME).is_file())
        [(program, arguments, environment)] = self.started
        self.assertEqual((program, arguments), (FIXTURE_FACTS["program"], [FIXTURE_FACTS["program"], "--resume", "x y"]))
        self.assertEqual(environment[FIXTURE_FACTS["config_folder_variable"]], str(wired))
        self.assertEqual(environment[WIRED_FOLDER_VARIABLE], str(wired))
        self.assertEqual(environment[LAUNCHED_WIRED_FOLDER_VARIABLE], str(wired))
        self.assertEqual(environment[PROFILE_FOLDER_VARIABLE], str(self.profile))
        self.assertEqual(environment[ENGINE_ROOT_VARIABLE], str(self.engine))
        self.assertEqual(environment[BRAND_VARIABLE], BRAND)
        self.assertNotIn(PROJECT_PROFILE_FOLDER_VARIABLE, environment)
        self.assertEqual(environment["HOME"], str(self.home))

    def test_a_known_project_profile_in_the_start_folder_is_laid_over(self) -> None:
        add_known_profile(self.engine, "shop", self.project_profile)
        code, stderr = self.launch(cwd=self.project)
        self.assertEqual((code, stderr), (0, ""))
        environment = self.started[0][2]
        self.assertEqual(environment[PROJECT_PROFILE_FOLDER_VARIABLE], str(self.project_profile))
        self.assertEqual(environment[WIRED_FOLDER_VARIABLE], str(self.wired_folder(self.profile, "shop")))
        self.assertFalse((self.project_profile / LOCAL_FOLDER_NAME).exists())

    def test_an_unknown_project_profile_is_named_with_the_call_that_adds_it_and_not_used(self) -> None:
        code, stderr = self.launch(cwd=self.project)
        self.assertEqual(code, 0)
        self.assertEqual(len(stderr.splitlines()), 1)
        self.assertTrue(stderr.strip().endswith(f"register {self.project_profile}"), stderr)
        environment = self.started[0][2]
        self.assertNotIn(PROJECT_PROFILE_FOLDER_VARIABLE, environment)
        self.assertEqual(environment[WIRED_FOLDER_VARIABLE], str(self.wired_folder(self.profile, "bakery")))

    def test_a_project_profile_above_the_start_folder_is_not_looked_for(self) -> None:
        add_known_profile(self.engine, "shop", self.project_profile)
        below = self.project / "orders"
        below.mkdir()
        code, stderr = self.launch(cwd=below)
        self.assertEqual((code, stderr), (0, ""))
        self.assertNotIn(PROJECT_PROFILE_FOLDER_VARIABLE, self.started[0][2])

    def test_the_profile_envs_reach_the_agent_and_a_secret_value_stays_out_of_the_wired_folder(self) -> None:
        write_envs(self.profile, {PLAIN_ENV: "https://bakery.example"})
        write_envs(self.profile, {SECRET_ENV: SECRET_VALUE}, [SECRET_ENV], local=True)
        code, stderr = self.launch()
        self.assertEqual((code, stderr), (0, ""))
        environment = self.started[0][2]
        self.assertEqual(environment[PLAIN_ENV], "https://bakery.example")
        self.assertEqual(environment[SECRET_ENV], SECRET_VALUE)
        self.assertEqual(files_holding(self.wired_folder(self.profile, "bakery"), SECRET_VALUE), [])

    def test_a_project_profile_env_wins_over_the_profile_env(self) -> None:
        write_envs(self.profile, {PLAIN_ENV: "from the profile"})
        write_envs(self.project_profile, {PLAIN_ENV: "from the project"})
        add_known_profile(self.engine, "shop", self.project_profile)
        code, stderr = self.launch(cwd=self.project)
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(self.started[0][2][PLAIN_ENV], "from the project")

    def test_an_env_named_as_a_session_variable_or_no_variable_is_not_set_and_is_reported(self) -> None:
        config_variable = FIXTURE_FACTS["config_folder_variable"]
        write_envs(self.profile, {WIRED_FOLDER_VARIABLE: "/elsewhere", config_variable.lower(): "/elsewhere", "1BAD": "value", PLAIN_ENV: "kept"})
        code, stderr = self.launch()
        self.assertEqual(code, 0)
        environment = self.started[0][2]
        wired = str(self.wired_folder(self.profile, "bakery"))
        self.assertEqual((environment[WIRED_FOLDER_VARIABLE], environment[config_variable]), (wired, wired))
        self.assertNotIn(config_variable.lower(), environment)
        self.assertNotIn("1BAD", environment)
        self.assertEqual(environment[PLAIN_ENV], "kept")
        lines = stderr.splitlines()
        self.assertEqual(len(lines), 3, stderr)
        for name in (WIRED_FOLDER_VARIABLE, config_variable.lower(), "1BAD"):
            self.assertTrue(any(name in line for line in lines), name)

    def test_on_windows_the_agent_that_the_launch_waits_for_gets_the_profile_envs(self) -> None:
        write_envs(self.profile, {PLAIN_ENV: "on windows"})
        write_program(self.programs / FIXTURE_FACTS["program"], FAKE_AGENT.format(python=sys.executable))
        output = self.base / "environment.json"
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            code = launch.main(
                ["--profile", str(self.profile), "--brand", BRAND, "--", str(output)],
                environ=dict(os.environ),
                cwd=str(self.base),
                engine_root=str(self.engine),
                machine=Machine(WINDOWS, self.home, "/bin/zsh", refuse_windows_shell),
            )
        self.assertEqual((code, stderr.getvalue()), (0, ""))
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))[PLAIN_ENV], "on windows")

    def test_a_launch_that_waits_gives_the_agent_exit_code(self) -> None:
        self.start = lambda program, arguments, environment: 7
        self.assertEqual(self.launch()[0], 7)

    def test_windows_waits_for_the_agent_and_other_platforms_replace_the_process(self) -> None:
        self.assertIs(launch.starter_for(WINDOWS), launch.start_and_wait)
        self.assertIs(launch.starter_for(MAC), launch.start_with_exec)
        agent = self.programs / "exits-three"
        write_program(agent, f"#!{sys.executable}\nimport os, sys\nopen(sys.argv[1], 'w').write(os.environ['MARK'])\nsys.exit(3)\n")
        output = self.base / "mark.txt"
        code = launch.start_and_wait(agent.name, [agent.name, str(output)], {"PATH": str(self.programs), "MARK": "seen"})
        self.assertEqual((code, output.read_text(encoding="utf-8")), (3, "seen"))

    def test_a_brand_without_launch_facts_starts_nothing(self) -> None:
        code, stderr = self.launch(brand=BRAND_WITHOUT_FACTS)
        self.assertEqual(code, 1)
        self.assertIn(BRAND_WITHOUT_FACTS, stderr)
        self.assertEqual(self.started, [])

    def test_a_folder_without_a_profile_or_a_bad_brand_starts_nothing(self) -> None:
        (self.profile / PROFILE_FILE_NAME).unlink()
        self.assertEqual(self.launch()[0], 1)
        self.make_profile(self.profile, {"name": "bakery"})
        self.assertEqual(self.launch(brand="shared")[0], 1)
        self.assertEqual(self.started, [])

    def test_a_launcher_really_starts_the_fake_program_in_place_of_itself(self) -> None:
        agent = self.programs / FIXTURE_FACTS["program"]
        write_program(agent, FAKE_AGENT.format(python=sys.executable))
        write_envs(self.profile, {PLAIN_ENV: "replaced"})
        output = self.base / "environment.json"
        environment = {"HOME": str(self.home), "PATH": str(self.programs), "PYTHONPATH": str(self.engine)}
        command = [sys.executable, "-m", "baseline.scripts.launch", "--profile", str(self.profile), "--brand", BRAND, "--", str(output)]
        finished = subprocess.run(command, cwd=str(self.base), env=environment, capture_output=True, text=True, timeout=60)
        self.assertEqual((finished.returncode, finished.stderr), (0, ""))
        seen = json.loads(output.read_text(encoding="utf-8"))
        wired = self.wired_folder(self.profile, "bakery")
        self.assertEqual(seen[FIXTURE_FACTS["config_folder_variable"]], str(wired))
        self.assertEqual(seen[ENGINE_ROOT_VARIABLE], str(self.engine))
        self.assertEqual(seen[PLAIN_ENV], "replaced")


if __name__ == "__main__":
    unittest.main()
