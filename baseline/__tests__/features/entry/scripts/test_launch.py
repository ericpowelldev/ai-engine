"""Tests of launching, in a temporary engine root and a temporary home: the session's variables, the pickup of a project's profile, wiring at every start, and starting the program of the launch facts, once for real with a fake program."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from typing import List, Mapping, Optional
from unittest import mock

from baseline.__tests__.engine_test_helpers import write_json, write_program
from baseline.__tests__.features.entry.scripts.temporary_engine_case import BRAND, BRAND_WITHOUT_FACTS, FIXTURE_FACTS, TemporaryEngineTestCase, write_facts
from baseline.file_names import LAUNCH_FACTS_PATH, LOCAL_FOLDER_NAME, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME
from baseline.features.launching.machine import LINUX, MAC, WINDOWS, Machine
from baseline.features.launching.variables import (
    BRAND_VARIABLE,
    ENGINE_ROOT_VARIABLE,
    LAUNCHED_WIRED_FOLDER_VARIABLE,
    PROFILE_FOLDER_VARIABLE,
    PROJECT_PROFILE_FOLDER_VARIABLE,
    SESSION_VARIABLES,
    WIRED_FOLDER_VARIABLE,
)
from baseline.features.profiles.known import add_known_profile
from baseline.features.entry.scripts import launch
from baseline.features.entry.script_output import USAGE_EXIT_CODE
from lib.__tests__.environments import system_variables

# CONSTANTS ---------------------------------------------------------------- #

# A fake agent: writes its environment as JSON to the file named by its first argument.
FAKE_AGENT = '#!{python}\nimport json, os, sys\nopen(sys.argv[1], "w").write(json.dumps(dict(os.environ)))\n'

PLAIN_ENV = "BAKERY_SITE"
SECRET_ENV = "BAKERY_KEY"
SECRET_VALUE = "secret-value-5f1c"

# HELPERS ---------------------------------------------------------------- #


def write_envs(profile: Path, envs: dict, secrets: Optional[dict] = None) -> None:
    """Write a profile's `.local/env.json`."""
    write_json(profile / LOCAL_FOLDER_NAME / "env.json", {"envs": envs, "secrets": secrets or {}})


def files_holding(folder: Path, text: str) -> List[str]:
    """List the files under a folder whose bytes hold a text."""
    needle = text.encode("utf-8")
    return [str(path) for path in folder.rglob("*") if path.is_file() and needle in path.read_bytes()]


# CORE - LAUNCH TESTS ---------------------------------------------------------------- #

class LaunchTest(TemporaryEngineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.profile = self.make_profile(self.base / "profiles" / "bakery", {"name": "bakery"})
        self.project = self.base / "projects" / "shop"
        self.project_profile = self.make_profile(self.project / PROJECT_PROFILE_FOLDER_NAME, {"name": "shop"})
        self.started: List[tuple] = []

    def start(self, program: str, arguments: List[str], environment: Mapping[str, str]) -> None:
        """Note the start in place of replacing the process."""
        self.started.append((program, arguments, dict(environment)))

    def launch(self, brand: str = BRAND, cwd: Optional[Path] = None, environ: Optional[dict] = None, agent_arguments=("--resume", "x y"), program: str = FIXTURE_FACTS["program"]) -> tuple:
        """Launch the profile with the noting start, and give the exit code and what was printed on stderr."""
        stderr = io.StringIO()
        argv = ["--profile", str(self.profile), "--brand", brand, "--program", program, "--", *agent_arguments]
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

    def test_an_abbreviated_option_is_refused_and_the_usage_names_the_entry_script(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as refused:
            launch.parse_arguments(["--prof", "x", "--brand", "b", "--program", "p"])
        self.assertEqual(refused.exception.code, USAGE_EXIT_CODE)
        self.assertTrue(stderr.getvalue().startswith(f"usage: engine.py {launch.SCRIPT_NAME}"))

    def test_it_wires_and_starts_the_program_with_the_agent_arguments_and_the_session_variables(self) -> None:
        stale = dict(os.environ, **{PROJECT_PROFILE_FOLDER_VARIABLE: "/an/earlier/session"})
        code, stderr = self.launch(environ=stale)
        self.assertEqual((code, stderr), (0, ""))
        wired = self.wired_folder(self.profile)
        self.assertTrue((wired / LAUNCH_FACTS_PATH).is_file())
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
        add_known_profile(self.engine, self.project_profile)
        code, stderr = self.launch(cwd=self.project)
        self.assertEqual((code, stderr), (0, ""))
        environment = self.started[0][2]
        self.assertEqual(environment[PROJECT_PROFILE_FOLDER_VARIABLE], str(self.project_profile))
        self.assertEqual(environment[WIRED_FOLDER_VARIABLE], str(self.wired_folder(self.profile, project_profile=self.project_profile)))
        self.assertFalse((self.project_profile / LOCAL_FOLDER_NAME).exists())

    def test_an_unknown_project_profile_is_named_with_the_call_that_adds_it_and_not_used(self) -> None:
        code, stderr = self.launch(cwd=self.project)
        self.assertEqual(code, 0)
        self.assertEqual(len(stderr.splitlines()), 1)
        self.assertIn(launch.REGISTER_WORD, stderr)
        self.assertIn(str(self.project_profile), stderr.partition(launch.REGISTER_WORD)[2])
        environment = self.started[0][2]
        self.assertNotIn(PROJECT_PROFILE_FOLDER_VARIABLE, environment)
        self.assertEqual(environment[WIRED_FOLDER_VARIABLE], str(self.wired_folder(self.profile)))

    def test_a_project_profile_above_the_start_folder_is_not_looked_for(self) -> None:
        add_known_profile(self.engine, self.project_profile)
        below = self.project / "orders"
        below.mkdir()
        code, stderr = self.launch(cwd=below)
        self.assertEqual((code, stderr), (0, ""))
        self.assertNotIn(PROJECT_PROFILE_FOLDER_VARIABLE, self.started[0][2])

    def test_the_agent_receives_no_env_of_the_profile(self) -> None:
        write_envs(self.profile, {PLAIN_ENV: "https://bakery.example"}, {SECRET_ENV: SECRET_VALUE})
        code, stderr = self.launch()
        self.assertEqual((code, stderr), (0, ""))
        environment = self.started[0][2]
        self.assertNotIn(PLAIN_ENV, environment)
        self.assertNotIn(SECRET_ENV, environment)
        wired = str(self.wired_folder(self.profile))
        self.assertEqual(environment[FIXTURE_FACTS["config_folder_variable"]], wired)
        self.assertEqual(environment[WIRED_FOLDER_VARIABLE], wired)
        self.assertEqual(files_holding(self.wired_folder(self.profile), SECRET_VALUE), [])

    def test_a_launch_that_waits_gives_the_agent_exit_code(self) -> None:
        self.start = lambda program, arguments, environment: 7
        self.assertEqual(self.launch()[0], 7)

    def test_windows_waits_for_the_agent_and_other_platforms_replace_the_process(self) -> None:
        self.assertIs(launch.starter_for(WINDOWS), launch.start_and_wait)
        self.assertIs(launch.starter_for(MAC), launch.start_with_exec)
        agent = self.programs / "exits-three"
        write_program(agent, f"#!{sys.executable}\nimport os, sys\nopen(sys.argv[1], 'w').write(os.environ['MARK'])\nsys.exit(3)\n")
        output = self.base / "mark.txt"
        code = launch.start_and_wait(agent.name, [agent.name, str(output)], {**system_variables(), "PATH": str(self.programs), "MARK": "seen"})
        self.assertEqual((code, output.read_text(encoding="utf-8")), (3, "seen"))

    def test_a_brand_without_launch_facts_starts_the_program_of_the_launcher_with_one_line(self) -> None:
        code, stderr = self.launch(brand=BRAND_WITHOUT_FACTS, program="fallback-agent")
        self.assertEqual(code, 0)
        self.assertEqual(len(stderr.splitlines()), 1, stderr)
        self.assertIn(BRAND_WITHOUT_FACTS, stderr)
        [(program, arguments, environment)] = self.started
        self.assertEqual((program, arguments[0]), ("fallback-agent", "fallback-agent"))
        self.assertIn(WIRED_FOLDER_VARIABLE, environment)
        self.assertNotIn(FIXTURE_FACTS["config_folder_variable"], environment)

    def test_a_failed_wiring_still_starts_the_program_with_one_line(self) -> None:
        stale = dict(os.environ, **{WIRED_FOLDER_VARIABLE: "/an/earlier/session"})
        with mock.patch("baseline.features.entry.scripts.launch.wire_profile", side_effect=RuntimeError("broken")):
            code, stderr = self.launch(program="fallback-agent", environ=stale)
        self.assertEqual(code, 0)
        self.assertEqual(len(stderr.splitlines()), 1, stderr)
        self.assertIn("broken", stderr)
        [(program, _arguments, environment)] = self.started
        self.assertEqual(program, "fallback-agent")
        for name in SESSION_VARIABLES:
            self.assertNotIn(name, environment)

    def test_a_missing_profile_starts_the_program_with_a_line_and_no_path_into_its_folder(self) -> None:
        shutil.rmtree(self.profile)
        kept = {"HOME": str(self.home), "PATH": os.pathsep.join([str(self.profile / "bin"), "/bin"]), "OVEN": "hot"}
        dropped = {FIXTURE_FACTS["config_folder_variable"]: str(self.wired_folder(self.profile)), WIRED_FOLDER_VARIABLE: "/an/earlier/session"}
        code, stderr = self.launch(environ={**kept, **dropped}, program="fallback-agent")
        self.assertEqual((code, len(stderr.splitlines())), (0, 1), stderr)
        self.assertEqual(self.started, [("fallback-agent", ["fallback-agent", "--resume", "x y"], kept)])
        self.assertFalse(self.profile.exists())

    def test_a_brand_that_cannot_be_wired_starts_the_program_with_a_line(self) -> None:
        code, stderr = self.launch(brand="shared", program="fallback-agent")
        self.assertEqual(code, 0)
        self.assertTrue(stderr)
        self.assertEqual([entry[0] for entry in self.started], ["fallback-agent"])

    def launch_flagged(self, flag: str, brand: str = BRAND, platform: str = MAC, agent_arguments=()) -> tuple:
        """Launch the profile with a flag and no program, and give the exit code and what was printed on stderr."""
        stderr = io.StringIO()
        argv = ["--profile", str(self.profile), "--brand", brand, flag, "--", *agent_arguments]
        environ = dict(os.environ, **{WIRED_FOLDER_VARIABLE: "/an/earlier/session", FIXTURE_FACTS["config_folder_variable"]: "/a/machine/folder"})
        with contextlib.redirect_stderr(stderr):
            code = launch.main(argv, environ=environ, cwd=str(self.base), engine_root=str(self.engine), machine=Machine(platform, self.home), start_program=self.start)
        return code, stderr.getvalue()

    def hand_desktop_facts(self, desktop: dict) -> None:
        """Make the fixture brand hand these desktop facts."""
        write_facts(self.engine, {**FIXTURE_FACTS, "desktop": desktop})

    def test_wired_only_starts_the_program_of_the_launch_facts_on_the_wired_folder(self) -> None:
        code, stderr = self.launch_flagged("--wired-only", agent_arguments=("--resume",))
        self.assertEqual((code, stderr), (0, ""))
        [(program, arguments, environment)] = self.started
        self.assertEqual((program, arguments), (FIXTURE_FACTS["program"], [FIXTURE_FACTS["program"], "--resume"]))
        self.assertEqual(environment[FIXTURE_FACTS["config_folder_variable"]], str(self.wired_folder(self.profile)))

    def test_wired_only_starts_nothing_when_the_wiring_raises_or_hands_no_facts(self) -> None:
        with mock.patch("baseline.features.entry.scripts.launch.wire_profile", side_effect=RuntimeError("broken")):
            raised = self.launch_flagged("--wired-only")
        for label, (code, stderr) in (("broken", raised), (BRAND_WITHOUT_FACTS, self.launch_flagged("--wired-only", brand=BRAND_WITHOUT_FACTS))):
            with self.subTest(label=label):
                self.assertEqual((code, len(stderr.splitlines())), (1, 1), stderr)
                self.assertIn(label, stderr)
                self.assertIn("nothing starts", stderr)
        self.assertEqual(self.started, [])

    def test_wired_only_starts_nothing_without_a_profile(self) -> None:
        shutil.rmtree(self.profile)
        code, stderr = self.launch_flagged("--wired-only")
        self.assertEqual((code, len(stderr.splitlines()), self.started), (1, 1, []), stderr)
        self.assertFalse(self.profile.exists())

    def test_wired_only_starts_nothing_when_the_profile_cannot_be_read(self) -> None:
        (self.profile / "profile.json").write_text("{", encoding="utf-8")
        code, stderr = self.launch_flagged("--wired-only")
        self.assertEqual((code, self.started), (1, []), stderr)
        self.assertIn("nothing starts", stderr)

    def test_a_desktop_start_sets_only_the_variable_of_the_app(self) -> None:
        self.hand_desktop_facts({"variable": "BRANDX_APP_HOME", "mac_app": "Brandx App", "windows_program": "brandx-app"})
        for platform, words in ((MAC, ["open", "-a", "Brandx App", "--env"]), (WINDOWS, ["brandx-app"])):
            with self.subTest(platform=platform):
                self.started.clear()
                code, stderr = self.launch_flagged("--desktop", platform=platform)
                self.assertEqual(code, 0, stderr)
                self.assertIn("quit completely", stderr)
                [(program, arguments, environment)] = self.started
                wired = environment["BRANDX_APP_HOME"]
                self.assertTrue(wired.startswith(str(self.profile)), wired)
                if platform == MAC:
                    words = words + [f"BRANDX_APP_HOME={wired}"]
                self.assertEqual((program, arguments), (words[0], words))
                self.assertEqual([name for name in SESSION_VARIABLES if name in environment], [])

    def test_a_desktop_start_that_cannot_be_made_starts_nothing_with_one_line(self) -> None:
        app = {"variable": "BRANDX_APP_HOME", "mac_app": "Brandx App"}
        cases = (
            ("no desktop facts", None, MAC, ()),
            ("no app of the platform", {"variable": "BRANDX_APP_HOME", "windows_program": "brandx-app"}, MAC, ()),
            ("no variable", {"mac_app": "Brandx App"}, MAC, ()),
            ("another platform", app, LINUX, ()),
            ("agent arguments", app, MAC, ("--resume",)),
        )
        for label, desktop, platform, agent_arguments in cases:
            with self.subTest(case=label):
                if desktop is not None:
                    self.hand_desktop_facts(desktop)
                code, stderr = self.launch_flagged("--desktop", platform=platform, agent_arguments=agent_arguments)
                self.assertEqual((code, len(stderr.splitlines()), self.started), (1, 1, []), stderr)

    def test_a_desktop_start_on_windows_does_not_wait_for_the_app(self) -> None:
        self.assertIs(launch.desktop_starter_for(WINDOWS), launch.start_without_waiting)
        self.assertIs(launch.desktop_starter_for(MAC), launch.start_with_exec)
        app = self.programs / "slow-app"
        release = self.base / "release"
        write_program(app, f"#!{sys.executable}\nimport os, time\nfor _ in range(600):\n    if os.path.exists({str(release)!r}): break\n    time.sleep(0.05)\n")
        processes = []
        real_popen = subprocess.Popen
        with mock.patch.object(launch.subprocess, "Popen", side_effect=lambda *a, **k: processes.append(real_popen(*a, **k))):
            self.assertEqual(launch.start_without_waiting(app.name, [app.name], {**system_variables(), "PATH": str(self.programs)}), 0)
        self.assertIsNone(processes[0].poll())
        release.write_text("", encoding="utf-8")
        processes[0].wait(timeout=60)

    @unittest.skipUnless(os.name == "nt", "only Windows starts a batch file")
    def test_a_batch_file_that_only_passes_its_arguments_on_gives_its_program(self) -> None:
        self.programs.mkdir(parents=True, exist_ok=True)
        inner = self.programs / "inner" / "tool.exe"
        inner.parent.mkdir()
        inner.write_bytes(b"")
        environment = {"PATH": str(self.programs)}
        packaged = '\nGOTO start\n:find_dp0\nSET dp0=%~dp0\nEXIT /b\n:start\nSETLOCAL\nCALL :find_dp0\n"%dp0%\\inner\\tool.exe"   %*'
        cases = (("passes", packaged, inner), ("sets", 'set SHOP=1\n"%~dp0inner\\tool.exe" %*', None), ("gone", '"%~dp0gone.exe" %*', None), ("other", "echo %*", None))
        for name, line, expected in cases:
            with self.subTest(name=name):
                batch = self.programs / f"{name}.cmd"
                batch.write_text(f"@echo off\n{line}\n", encoding="utf-8")
                self.assertTrue(os.path.samefile(launch.program_to_start(name, environment), expected or batch))

    def test_a_launcher_really_starts_the_fake_program_in_place_of_itself(self) -> None:
        agent = self.programs / FIXTURE_FACTS["program"]
        write_program(agent, FAKE_AGENT.format(python=sys.executable))
        write_envs(self.profile, {PLAIN_ENV: "replaced"})
        output = self.base / "environment.json"
        environment = {**system_variables(), "HOME": str(self.home), "PATH": str(self.programs), "PYTHONPATH": str(self.engine)}
        command = [sys.executable, "-m", "baseline.features.entry.scripts.launch", "--profile", str(self.profile), "--brand", BRAND, "--program", FIXTURE_FACTS["program"], "--", str(output)]
        finished = subprocess.run(command, cwd=str(self.base), env=environment, capture_output=True, text=True, timeout=60)
        self.assertEqual((finished.returncode, finished.stderr), (0, ""))
        seen = json.loads(output.read_text(encoding="utf-8"))
        wired = self.wired_folder(self.profile)
        self.assertEqual(seen[FIXTURE_FACTS["config_folder_variable"]], str(wired))
        self.assertEqual(seen[ENGINE_ROOT_VARIABLE], str(self.engine))
        self.assertNotIn(PLAIN_ENV, seen)


if __name__ == "__main__":
    unittest.main()
