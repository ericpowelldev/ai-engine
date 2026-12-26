"""Tests of a project's launchers, in a temporary project with its own engine root of links, a temporary home, and a fake agent: the files written and what they refuse, and the shell launchers run for real, with an engine that is a real git submodule too."""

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

from baseline.__tests__.engine_test_helpers import write_program
from baseline.__tests__.features.entry.scripts.temporary_engine_case import BRAND, FIXTURE_FACTS, TemporaryEngineTestCase, make_engine, write_facts
from baseline.__tests__.features.entry.scripts.temporary_git import commit_all, git, git_environment, make_repository
from baseline.file_names import LOCAL_FOLDER_NAME, PROFILE_FILE_NAME
from baseline.features.entry.scripts import create_launchers
from baseline.features.launching.launcher_texts import CMD_SUFFIX
from baseline.features.launching.launchers import EXECUTABLE_MODE
from baseline.features.launching.machine import MAC, WINDOWS, Machine
from baseline.features.launching.project_launcher_texts import WRITTEN_NOTE
from baseline.features.launching.project_launchers import SHELL_SUFFIX
from baseline.features.wired_folder.location import wired_folder_of
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

TIMEOUT_SECONDS = 60
CONFIG_VARIABLE = FIXTURE_FACTS["config_folder_variable"]
CLI = f"launch_{BRAND}_cli"
DESKTOP = f"launch_{BRAND}_desktop"

# Names that a shell reads specially, for the folders that a launcher's text holds.
ENGINE_PARTS = ("tools $1 `x`", "the engine")
PROFILE_PARTS = ("process 100% $HOME" if os.name == "nt" else 'process "q" 100% $HOME', "profiles", "shop's")

# The variable that a newer version of the engine sets for the agent.
NEWER_CONFIG_VARIABLE = "BRANDX_NEWER_FOLDER"

DESKTOP_FACTS = {"variable": CONFIG_VARIABLE, "mac_app": "Brandx App", "windows_program": "brandx-app"}

# A fake agent: notes its arguments, folder, and environment, and leaves with the code it is told.
FAKE_AGENT = """#!{python}
import json, os, sys
note = {{"arguments": sys.argv[1:], "folder": os.getcwd(), "environment": dict(os.environ)}}
open(os.environ["AGENT_OUTPUT"], "w").write(json.dumps(note))
sys.exit(int(os.environ.get("AGENT_EXIT", "0")))
"""

# CORE - TEST CASE ---------------------------------------------------------------- #


class ProjectTestCase(TemporaryEngineTestCase):
    """Each test has a project folder that holds its own engine and profile."""

    def setUp(self) -> None:
        super().setUp()
        self.project = self.base / "shop project"
        self.engine_path = "/".join(ENGINE_PARTS)
        self.project_engine = make_engine(self.project.joinpath(*ENGINE_PARTS))
        self.profile = self.make_profile(self.project.joinpath(*PROFILE_PARTS), {"name": "shop"})

    def create(self, platform: str = MAC, profile: Path = None, folder: Path = None) -> tuple:
        """Run `create-launchers` for the project, and give its exit code, its output, and its stderr."""
        output, stderr = io.StringIO(), io.StringIO()
        argv = ["--profile", str(profile or self.profile), "--folder", str(folder or self.project)]
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = create_launchers.main(argv, environ=dict(os.environ), engine_root=str(self.project_engine), machine=Machine(platform, self.home))
        return code, output.getvalue(), stderr.getvalue()

    def launcher_names(self) -> list:
        """List the launcher files in the project folder."""
        return sorted(path.name for path in self.project.glob("launch_*"))


# CORE - WRITING TESTS ---------------------------------------------------------------- #


class CreateLaunchersTest(ProjectTestCase):
    def test_a_brand_gets_both_forms_of_its_launcher_on_every_platform_with_relative_paths_only(self) -> None:
        code, output, stderr = self.create()
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(self.launcher_names(), [CLI + CMD_SUFFIX, CLI + SHELL_SUFFIX])
        shell = (self.project / (CLI + SHELL_SUFFIX)).read_bytes()
        batch = (self.project / (CLI + CMD_SUFFIX)).read_bytes()
        self.assertNotIn(b"\r", shell)
        self.assertEqual(batch.count(b"\n"), batch.count(b"\r\n"))
        for text in (shell, batch):
            self.assertIn(WRITTEN_NOTE.encode(), text)
            self.assertNotIn(str(self.base).encode(), text)
        self.assertIn(b"100%% $HOME", batch)
        if os.name != "nt":
            self.assertEqual((self.project / (CLI + SHELL_SUFFIX)).stat().st_mode & 0o777, EXECUTABLE_MODE)
        self.assertNotIn("update-index", output)

    def test_desktop_launchers_follow_the_facts_of_each_platform(self) -> None:
        for app, suffix in (("mac_app", SHELL_SUFFIX), ("windows_program", CMD_SUFFIX)):
            with self.subTest(app=app):
                write_facts(self.project_engine, {**FIXTURE_FACTS, "desktop": {"variable": CONFIG_VARIABLE, app: "brandx-app"}})
                self.assertEqual(self.create()[0], 0)
                self.assertEqual(self.launcher_names(), sorted([CLI + CMD_SUFFIX, CLI + SHELL_SUFFIX, DESKTOP + suffix]))
                (self.project / (DESKTOP + suffix)).unlink()

    def test_on_windows_it_prints_the_call_that_marks_the_shell_launchers_as_executable(self) -> None:
        code, output, _stderr = self.create(platform=WINDOWS)
        self.assertEqual(code, 0)
        [line] = [line for line in output.splitlines() if "update-index --add --chmod=+x" in line]
        self.assertIn(CLI + SHELL_SUFFIX, line)
        self.assertNotIn(CLI + CMD_SUFFIX, line)

    def test_the_local_folders_are_added_to_the_ignore_file_once_and_its_lines_are_kept(self) -> None:
        ignore = self.project / ".gitignore"
        ignore.write_text("build/", encoding="utf-8")
        self.create()
        self.create()
        self.assertEqual(ignore.read_text(encoding="utf-8"), f"build/\n**/{LOCAL_FOLDER_NAME}/\n")

    def test_a_pattern_for_the_project_folder_s_own_local_folder_does_not_count_for_those_below(self) -> None:
        ignore = self.project / ".gitignore"
        ignore.write_text(f"/{LOCAL_FOLDER_NAME}/\n", encoding="utf-8")
        self.create()
        self.assertEqual(ignore.read_text(encoding="utf-8"), f"/{LOCAL_FOLDER_NAME}/\n**/{LOCAL_FOLDER_NAME}/\n")

    def test_a_profile_that_cannot_be_read_gets_its_issues_and_nothing_is_written(self) -> None:
        (self.profile / PROFILE_FILE_NAME).write_text("{", encoding="utf-8")
        code, output, stderr = self.create()
        self.assertEqual((code, output), (1, ""), stderr)
        self.assertIn(str(self.profile), stderr)
        self.assertEqual(self.launcher_names(), [])
        self.assertFalse((self.project / ".gitignore").exists())
        self.assertFalse((self.profile / LOCAL_FOLDER_NAME).exists())

    def test_a_file_without_the_note_is_left_alone_and_the_rest_are_written(self) -> None:
        theirs = self.project / (CLI + SHELL_SUFFIX)
        theirs.write_text("#!/bin/sh\necho mine\n", encoding="utf-8")
        code, _output, stderr = self.create()
        self.assertEqual(code, 1)
        self.assertIn(str(theirs), stderr)
        self.assertEqual(theirs.read_text(encoding="utf-8"), "#!/bin/sh\necho mine\n")
        self.assertTrue((self.project / (CLI + CMD_SUFFIX)).is_file())

    def test_an_engine_or_a_profile_outside_the_project_is_refused(self) -> None:
        outside = self.make_profile(self.base / "elsewhere", {"name": "far"})
        inner = self.profile.parent
        for label, arguments in (("profile", {"profile": outside}), ("engine", {"folder": inner, "profile": self.profile})):
            with self.subTest(outside=label):
                code, _output, stderr = self.create(**arguments)
                self.assertEqual((code, len(stderr.splitlines())), (1, 1), stderr)
                self.assertIn(f"the {label} ", stderr)
        self.assertEqual(self.launcher_names(), [])
        self.assertEqual(list(inner.glob("launch_*")), [])


# CORE - LAUNCHER RUN TESTS ---------------------------------------------------------------- #


@unittest.skipIf(os.name == "nt", "the shell launcher runs on a POSIX system")
class ShellRunTestCase(ProjectTestCase):
    """Each test runs shell launchers, with a fake agent, in a project that is a git repository."""

    def setUp(self) -> None:
        super().setUp()
        write_program(self.programs / "python3", f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        write_program(self.programs / FIXTURE_FACTS["program"], FAKE_AGENT.format(python=sys.executable))
        self.note = self.base / "note.json"
        self.elsewhere = self.base / "elsewhere"
        self.elsewhere.mkdir()
        self.git_environment = git_environment(self.base)
        make_repository(self.project, self.git_environment)

    def run_launcher(self, launcher: Path, *arguments: str, **variables: str) -> subprocess.CompletedProcess:
        """Run a shell launcher from another folder, with only the temporary programs before the system's own."""
        environment = {
            "HOME": str(self.home),
            "PATH": os.pathsep.join([str(self.programs), "/usr/bin", "/bin"]),
            "AGENT_OUTPUT": str(self.note),
            "PYTHONDONTWRITEBYTECODE": "1",
            **self.git_environment,
            **variables,
        }
        return subprocess.run([str(launcher), *arguments], cwd=str(self.elsewhere), env=environment, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)

    def seen(self) -> dict:
        """Read what the fake agent noted."""
        return json.loads(self.note.read_text(encoding="utf-8"))


class ShellLauncherTest(ShellRunTestCase):
    def test_it_starts_the_agent_in_the_project_on_its_own_wiring_whatever_the_machine_holds(self) -> None:
        self.create()
        finished = self.run_launcher(self.project / (CLI + SHELL_SUFFIX), "two words", '$HOME "q"', AGENT_EXIT="7", **{CONFIG_VARIABLE: "/a/machine/wide/folder", "ENGINE_ROOT": "/a/machine/wide/engine"})
        self.assertEqual((finished.returncode, finished.stderr), (7, ""))
        seen = self.seen()
        self.assertEqual(seen["arguments"], ["two words", '$HOME "q"'])
        self.assertEqual(os.path.realpath(seen["folder"]), os.path.realpath(self.project))
        self.assertEqual(os.path.realpath(seen["environment"][CONFIG_VARIABLE]), os.path.realpath(wired_folder_of(self.profile, BRAND)))
        self.assertEqual(os.path.realpath(seen["environment"]["ENGINE_ROOT"]), os.path.realpath(self.project_engine.parent) + os.sep + ENGINE_PARTS[-1])

    def test_a_moved_project_launches_from_its_new_place(self) -> None:
        self.create()
        self.assertEqual(self.run_launcher(self.project / (CLI + SHELL_SUFFIX)).returncode, 0)
        # The engine of a test is made of links to the real engine, which a move keeps.
        moved = self.base / "moved" / "here"
        moved.parent.mkdir()
        self.project.rename(moved)
        finished = self.run_launcher(moved / (CLI + SHELL_SUFFIX))
        self.assertEqual((finished.returncode, finished.stderr), (0, ""))
        wired = os.path.realpath(self.seen()["environment"][CONFIG_VARIABLE])
        self.assertTrue(wired.startswith(os.path.realpath(moved) + os.sep), wired)

    def test_a_failing_wiring_starts_nothing(self) -> None:
        self.create()
        write_facts(self.project_engine, {"program": FIXTURE_FACTS["program"]})
        finished = self.run_launcher(self.project / (CLI + SHELL_SUFFIX))
        self.assertEqual(finished.returncode, 1, finished.stderr)
        self.assertIn("nothing starts", finished.stderr)
        self.assertFalse(self.note.exists())

    def test_a_missing_engine_is_fetched_as_a_submodule(self) -> None:
        self.create()
        entry = self.project_engine / ENTRY_SCRIPT_FILE_NAME
        source = os.readlink(entry)
        entry.unlink()
        called = self.base / "git.txt"
        write_program(self.programs / "git", f'#!/bin/sh\n[ "$1" = submodule ] || {{ PATH=/usr/bin:/bin; exec git "$@"; }}\nprintf "%s\\n" "$@" > "{called}"\n/bin/ln -s "{source}" "$5/{ENTRY_SCRIPT_FILE_NAME}"\n')
        finished = self.run_launcher(self.project / (CLI + SHELL_SUFFIX))
        self.assertEqual((finished.returncode, finished.stderr), (0, ""))
        self.assertEqual(called.read_text(encoding="utf-8").splitlines(), ["submodule", "update", "--init", "--", self.engine_path])

    def test_an_engine_that_stays_missing_stops_with_a_line(self) -> None:
        self.create()
        (self.project_engine / ENTRY_SCRIPT_FILE_NAME).unlink()
        write_program(self.programs / "git", "#!/bin/sh\nexit 1\n")
        finished = self.run_launcher(self.project / (CLI + SHELL_SUFFIX))
        self.assertEqual((finished.returncode, len(finished.stderr.splitlines())), (1, 1), finished.stderr)
        self.assertIn(f"{self.engine_path}/{ENTRY_SCRIPT_FILE_NAME} is missing", finished.stderr)

    def test_a_python_that_does_not_run_is_passed_over_and_none_stops_with_a_line(self) -> None:
        self.create()
        write_program(self.programs / "python", f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        write_program(self.programs / "python3", "#!/bin/sh\nexit 9\n")
        self.assertEqual(self.run_launcher(self.project / (CLI + SHELL_SUFFIX)).returncode, 0)
        write_program(self.programs / "python", "#!/bin/sh\nexit 9\n")
        finished = self.run_launcher(self.project / (CLI + SHELL_SUFFIX))
        self.assertEqual((finished.returncode, len(finished.stderr.splitlines())), (1, 1), finished.stderr)

    @unittest.skipUnless(sys.platform == "darwin", "the desktop launcher's shell form opens an app of macOS")
    def test_the_desktop_launcher_opens_the_app_on_the_wired_folder(self) -> None:
        write_facts(self.project_engine, {**FIXTURE_FACTS, "desktop": DESKTOP_FACTS})
        write_program(self.programs / "open", FAKE_AGENT.format(python=sys.executable))
        self.create()
        finished = self.run_launcher(self.project / (DESKTOP + SHELL_SUFFIX))
        self.assertEqual(finished.returncode, 0, finished.stderr)
        self.assertIn("quit completely", finished.stderr)
        arguments = self.seen()["arguments"]
        self.assertEqual(arguments[:3], ["-a", DESKTOP_FACTS["mac_app"], "--env"])
        variable, _separator, wired = arguments[3].partition("=")
        self.assertEqual((variable, os.path.realpath(wired)), (CONFIG_VARIABLE, os.path.realpath(wired_folder_of(self.profile, BRAND))))


# CORE - SUBMODULE TESTS ---------------------------------------------------------------- #


class SubmoduleLauncherTest(ShellRunTestCase):
    """The project's engine is a real git submodule, which a clone of the project has at an older version than the project records."""

    def setUp(self) -> None:
        super().setUp()
        self.engine_source = self.base / "engine source"
        self.project_engine.rename(self.engine_source)
        make_repository(self.engine_source, self.git_environment)
        (self.engine_source / ".gitignore").write_text(f"{LOCAL_FOLDER_NAME}/\n", encoding="utf-8")
        commit_all(self.engine_source, self.git_environment)
        self.git(self.project, "submodule", "add", str(self.engine_source), self.engine_path)
        self.assertEqual(self.create()[0], 0)
        commit_all(self.project, self.git_environment)

        self.clone = self.base / "a clone"
        self.git(self.base, "clone", "--recurse-submodules", str(self.project), str(self.clone))
        write_facts(self.engine_source, {**FIXTURE_FACTS, "config_folder_variable": NEWER_CONFIG_VARIABLE})
        commit_all(self.engine_source, self.git_environment)
        self.git(self.project_engine, "pull")
        commit_all(self.project, self.git_environment)
        self.git(self.clone, "pull", "--no-recurse-submodules")

    def git(self, folder: Path, *arguments: str) -> str:
        """Run real git in a folder, and give its output."""
        return git(folder, *arguments, environment=self.git_environment)

    def test_a_launch_updates_a_stale_engine_and_runs_the_updated_one(self) -> None:
        finished = self.run_launcher(self.clone / (CLI + SHELL_SUFFIX))
        self.assertEqual((finished.returncode, len(finished.stderr.splitlines())), (0, 1), finished.stderr)
        self.assertIn(NEWER_CONFIG_VARIABLE, self.seen()["environment"])
        self.assertEqual(self.git(self.clone, "status", "--porcelain"), "")

    def test_a_launch_goes_on_with_the_present_engine_when_its_remote_cannot_be_reached(self) -> None:
        self.engine_source.rename(self.base / "gone")
        finished = self.run_launcher(self.clone / (CLI + SHELL_SUFFIX))
        self.assertEqual((finished.returncode, len(finished.stderr.splitlines())), (0, 1), finished.stderr)
        self.assertIn("the present engine stays", finished.stderr)
        seen = self.seen()["environment"]
        self.assertIn(CONFIG_VARIABLE, seen)
        self.assertNotIn(NEWER_CONFIG_VARIABLE, seen)


if __name__ == "__main__":
    unittest.main()
