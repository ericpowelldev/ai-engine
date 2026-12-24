"""Tests of `sync-engine` with real git: a clone of a project whose engine is a submodule at an older version than the project records, the versions that are left alone, and what git cannot do."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.features.entry.scripts.temporary_git import SYSTEM_PATH, commit_all, git, git_environment, make_repository
from baseline.features.entry.script_output import USAGE_EXIT_CODE
from baseline.features.entry.scripts import sync_engine

# CONSTANTS ---------------------------------------------------------------- #

# The project's folder in its repository, and the engine's in the project, with names that git and a shell read specially.
PROJECT = "games/shop"
ENGINE = "tools [a-z] $1/the engine"

VERSION_FILE = "version.txt"

# CORE - TEST CASE ---------------------------------------------------------------- #


class SyncEngineTestCase(unittest.TestCase):
    """Each test has a copy of one clone, made once: the project records the second version of its engine, and the clone's engine is at the first."""

    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.shared = Path(os.path.realpath(temporary.name))
        cls.environment = git_environment(cls.shared)
        cls.source, author, cls.template = cls.shared / "engine", cls.shared / "author", cls.shared / "clone"
        make_repository(cls.source, cls.environment)
        cls.first = cls.commit_version(cls.source, "1")

        make_repository(author, cls.environment)
        cls.git(author, "submodule", "add", str(cls.source), f"{PROJECT}/{ENGINE}")
        commit_all(author, cls.environment)
        cls.git(cls.shared, "clone", "--recurse-submodules", str(author), str(cls.template))

        cls.second = cls.commit_version(cls.source, "2")
        cls.git(author / PROJECT / ENGINE, "pull")
        commit_all(author, cls.environment)
        cls.git(cls.template, "pull", "--no-recurse-submodules")

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(os.path.realpath(temporary.name))
        self.clone = self.base / "clone"
        shutil.copytree(self.template, self.clone, symlinks=True)
        self.project = self.clone / PROJECT
        self.engine = self.project / ENGINE

    @classmethod
    def git(cls, folder: Path, *arguments: str) -> str:
        """Run real git in a folder, and give its output."""
        return git(folder, *arguments, environment=cls.environment)

    @classmethod
    def commit_version(cls, engine: Path, version: str) -> str:
        """Commit a version of the engine in one of its repositories, and give the commit."""
        (engine / VERSION_FILE).write_text(version, encoding="utf-8")
        return commit_all(engine, cls.environment)

    def sync(self, project: Path = None, **variables: str) -> str:
        """Run `sync-engine` for a project, check that it lets a launch go on, and give what it printed."""
        project = project or self.project
        output, stderr = io.StringIO(), io.StringIO()
        environment = {"PATH": SYSTEM_PATH, **self.environment, **variables}
        with mock.patch.dict(os.environ, environment), contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = sync_engine.main(["--folder", str(project)], engine_root=str(project / ENGINE))
        self.assertEqual((code, output.getvalue()), (0, ""))
        return stderr.getvalue()

    def assert_engine(self, commit: str, printed: str, lines: int) -> None:
        """Check which commit the engine is at, and how many lines were printed."""
        self.assertEqual(self.git(self.engine, "rev-parse", "HEAD"), commit, printed)
        self.assertEqual(len(printed.splitlines()), lines, printed)


# CORE - FOLLOWING TESTS ---------------------------------------------------------------- #


class FollowingTest(SyncEngineTestCase):
    def test_a_stale_clone_is_updated_once_whatever_repository_the_environment_names(self) -> None:
        elsewhere = str(self.base / "elsewhere")
        printed = self.sync(GIT_DIR=elsewhere, GIT_INDEX_FILE=elsewhere, GIT_WORK_TREE=elsewhere)
        self.assert_engine(self.second, printed, lines=1)
        self.assertEqual((self.engine / VERSION_FILE).read_text(encoding="utf-8"), "2")
        self.assertEqual(self.git(self.clone, "status", "--porcelain"), "")
        self.assertEqual(self.sync(), "")

    def test_a_project_that_goes_back_to_an_older_engine_is_followed(self) -> None:
        self.sync()
        self.git(self.clone, "revert", "--no-edit", "HEAD")
        self.assert_engine(self.first, self.sync(), lines=1)

    def test_a_version_recorded_on_the_side_that_a_merge_dropped_is_followed(self) -> None:
        self.git(self.clone, "switch", "--quiet", "--create", "side", "HEAD~1")
        dropped = self.commit_version(self.engine, "side")
        commit_all(self.clone, self.environment)
        self.git(self.clone, "switch", "--quiet", "main")
        self.git(self.clone, "merge", "--strategy", "ours", "--no-edit", "side")
        self.assertEqual(self.git(self.engine, "rev-parse", "HEAD"), dropped)
        self.assert_engine(self.second, self.sync(), lines=1)


# CORE - LEFT ALONE TESTS ---------------------------------------------------------------- #


class LeftAloneTest(SyncEngineTestCase):
    def test_a_version_of_somebody_s_own_is_left_with_the_two_ways_on(self) -> None:
        own = self.commit_version(self.engine, "mine")
        printed = self.sync()
        self.assert_engine(own, printed, lines=1)
        for call in ("git add", "git submodule update --init"):
            self.assertIn(call, printed)

    def test_a_staged_newer_version_is_left_silently(self) -> None:
        own = self.commit_version(self.engine, "newer")
        self.git(self.clone, "add", "--all")
        self.assert_engine(own, self.sync(), lines=0)

    def test_an_engine_that_is_no_submodule_is_left_silently(self) -> None:
        copied = self.base / "copied"
        shutil.copytree(self.engine, copied / ENGINE, ignore=shutil.ignore_patterns(".git"))
        make_repository(copied, self.environment)
        self.assertEqual(self.sync(copied), "")
        commit_all(copied, self.environment)
        self.assertEqual(self.sync(copied), "")


# CORE - PROBLEM TESTS ---------------------------------------------------------------- #


class ProblemTest(SyncEngineTestCase):
    def test_local_changes_in_the_way_are_kept(self) -> None:
        (self.engine / VERSION_FILE).write_text("changed", encoding="utf-8")
        self.assert_engine(self.first, self.sync(), lines=1)
        self.assertEqual((self.engine / VERSION_FILE).read_text(encoding="utf-8"), "changed")

    def test_an_engine_whose_remote_cannot_be_reached_stays(self) -> None:
        self.git(self.engine, "remote", "set-url", "origin", str(self.base / "gone"))
        self.assert_engine(self.first, self.sync(), lines=1)

    def test_an_update_that_a_configuration_turns_off_is_not_said_to_be_done(self) -> None:
        name = self.git(self.clone, "config", "--file", ".gitmodules", "--name-only", "--list").splitlines()[0].rpartition(".")[0]
        self.git(self.clone, "config", f"{name}.update", "none")
        printed = self.sync()
        self.assert_engine(self.first, printed, lines=1)
        self.assertIn("the present engine stays", printed)

    def test_without_git_the_engine_stays(self) -> None:
        self.assert_engine(self.first, self.sync(PATH=str(self.base / "no programs")), lines=1)

    def test_a_project_without_a_repository_gets_one_line(self) -> None:
        plain = self.base / "plain"
        (plain / ENGINE).mkdir(parents=True)
        self.assertEqual(len(self.sync(plain, GIT_CEILING_DIRECTORIES=str(self.base)).splitlines()), 1)

    def test_a_submodule_without_its_own_repository_is_not_taken_for_the_project_s(self) -> None:
        (self.engine / ".git").unlink()
        self.assertIn("no git repository of its own", self.sync())

    def test_a_folder_that_is_missing_is_a_wrong_argument(self) -> None:
        with self.assertRaises(SystemExit) as stopped, contextlib.redirect_stderr(io.StringIO()):
            sync_engine.main(["--folder", str(self.base / "missing")])
        self.assertEqual(stopped.exception.code, USAGE_EXIT_CODE)


if __name__ == "__main__":
    unittest.main()
