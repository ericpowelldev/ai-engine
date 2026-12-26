"""Tests of pulling the engine, on git repositories in a temporary folder with a temporary bare origin and a temporary home, never on a real folder or a real remote."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.file_names import ENGINE_VERSION_FILE_NAME
from baseline.features.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.features.modules.module_code import import_module_file
from baseline.features.modules.engine_version import parse_version
from baseline.features.entry.script_output import USAGE_EXIT_CODE
from lib.files.files import remove_folder

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT = Path(__file__).resolve().parents[4] / "features" / "update" / "scripts" / "pull.py"
TIMEOUT_SECONDS = 60

# VARIABLES ---------------------------------------------------------------- #

PULL = import_module_file(SCRIPT)

# HELPERS ---------------------------------------------------------------- #


def git(folder: Path, *arguments: str) -> str:
    """Run git in a folder with the environment that the test set, giving its output and failing the test when git fails."""
    done = subprocess.run(["git", *arguments], cwd=str(folder), capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=TIMEOUT_SECONDS)
    if done.returncode != 0:
        raise AssertionError(f"git {arguments} failed: {done.stderr}")
    return done.stdout.strip()


# CORE - TESTS ---------------------------------------------------------------- #


class PullEngineTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        empty_config = self.root / "empty-gitconfig"
        empty_config.write_text("", encoding="utf-8")
        home = self.root / "home"
        home.mkdir()
        isolated = {
            "HOME": str(home),
            "USERPROFILE": str(home),
            "GIT_CONFIG_GLOBAL": str(empty_config),
            "GIT_CONFIG_SYSTEM": str(empty_config),
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        patcher = mock.patch.dict(os.environ, isolated)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.origin = self.root / "origin.git"
        self.origin.mkdir()
        git(self.origin, "init", "--quiet", "--bare", "-b", "main")
        self.work = self.root / "work"
        self.work.mkdir()
        git(self.work, "init", "--quiet", "-b", "main")
        git(self.work, "config", "user.name", "Test Author")
        git(self.work, "config", "user.email", "author@example.invalid")
        git(self.work, "remote", "add", PULL.REMOTE_NAME, str(self.origin))
        self.release("0.8.0", "v0.8.0")
        self.engine = self.root / "engine"
        git(self.root, "clone", "--quiet", str(self.origin), str(self.engine))
        git(self.engine, "checkout", "--quiet", "v0.8.0")

    def release(self, version: str, tag: str) -> None:
        """Commit a version file in the working repository, tag the commit, and publish it to the origin."""
        (self.work / ENGINE_VERSION_FILE_NAME).write_text(f'{{"version": "{version}"}}\n', encoding="utf-8")
        git(self.work, "add", ENGINE_VERSION_FILE_NAME)
        git(self.work, "commit", "--quiet", "-m", f"version {version}")
        git(self.work, "tag", tag)
        git(self.work, "push", "--quiet", PULL.REMOTE_NAME, "main", "--tags")

    def head_of_engine(self) -> str:
        """Give the commit the engine folder is on."""
        return git(self.engine, "rev-parse", "HEAD")

    def run_main(self, folder: Path):
        """Run the script's main on a folder and give its exit code, its output, and its messages."""
        output, messages = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(messages):
            code = PULL.main([], {ENGINE_ROOT_VARIABLE: str(folder)})
        return code, output.getvalue(), messages.getvalue()

    # Moves //

    def test_the_newest_stable_tag_is_checked_out_and_tags_of_other_forms_are_ignored(self) -> None:
        self.release("0.9.0", "v0.9.0")
        self.release("0.9.1", "release-0.9.1")
        self.release("0.9.2", "v0.9.2-rc1")
        code, output, _ = self.run_main(self.engine)
        self.assertEqual(code, 0)
        self.assertEqual(self.head_of_engine(), git(self.engine, "rev-parse", "v0.9.0^{commit}"))
        self.assertIn("0.9.0", (self.engine / ENGINE_VERSION_FILE_NAME).read_text(encoding="utf-8"))
        self.assertIn("0.8.0", output)
        self.assertNotIn(PULL.CHANGELOG_FILE_NAME, output)

    def test_the_folder_that_the_argument_names_wins_over_the_engine_that_runs(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as messages:
            code = PULL.main([str(self.engine)], {ENGINE_ROOT_VARIABLE: str(self.engine / "absent")})
        self.assertEqual((code, messages.getvalue()), (0, ""))

    def test_versions_compare_by_number_and_not_by_text(self) -> None:
        self.release("0.9.0", "v0.9.0")
        self.release("0.10.0", "v0.10.0")
        self.assertEqual(PULL.pull_engine(self.engine).new, parse_version("0.10.0"))

    def test_a_local_tag_higher_than_every_remote_tag_is_not_chosen(self) -> None:
        self.release("0.9.0", "v0.9.0")
        git(self.engine, "tag", "v7.0.0")
        result = PULL.pull_engine(self.engine)
        self.assertEqual(result.new, parse_version("0.9.0"))
        self.assertEqual(self.head_of_engine(), git(self.engine, "rev-parse", "v0.9.0^{commit}"))

    def test_nothing_newer_changes_nothing_and_a_second_pull_finds_nothing_newer(self) -> None:
        before = self.head_of_engine()
        self.assertFalse(PULL.pull_engine(self.engine).moved)
        self.assertEqual(self.head_of_engine(), before)
        self.release("0.9.0", "v0.9.0")
        self.assertTrue(PULL.pull_engine(self.engine).moved)
        self.assertFalse(PULL.pull_engine(self.engine).moved)

    def test_a_new_breaking_number_points_to_the_changelog(self) -> None:
        self.release("1.0.0", "v1.0.0")
        result = PULL.pull_engine(self.engine)
        self.assertTrue(result.breaking_changed)
        self.assertTrue(any(PULL.CHANGELOG_FILE_NAME in line for line in PULL.describe_pull(result)))

    # Refusals //

    def test_a_folder_with_uncommitted_changes_is_refused_and_left_alone(self) -> None:
        self.release("0.9.0", "v0.9.0")
        before = self.head_of_engine()
        (self.engine / ENGINE_VERSION_FILE_NAME).write_text('{"version": "0.8.0", "edited": true}\n', encoding="utf-8")
        code, output, messages = self.run_main(self.engine)
        self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
        self.assertTrue(messages.strip())
        self.assertEqual(self.head_of_engine(), before)
        self.assertIn("edited", (self.engine / ENGINE_VERSION_FILE_NAME).read_text(encoding="utf-8"))

    def test_a_folder_that_is_no_repository_or_not_its_top_is_refused(self) -> None:
        plain = self.root / "plain"
        plain.mkdir()
        (plain / ENGINE_VERSION_FILE_NAME).write_text('{"version": "0.8.0"}\n', encoding="utf-8")
        inside = self.engine / "inside"
        inside.mkdir()
        for folder in (plain, inside):
            with self.subTest(folder=folder.name), self.assertRaises(PULL.PullRefused):
                PULL.pull_engine(folder)

    def test_an_unusable_version_file_is_refused(self) -> None:
        git(self.engine, "config", "user.name", "Test Author")
        git(self.engine, "config", "user.email", "author@example.invalid")
        (self.engine / ENGINE_VERSION_FILE_NAME).unlink()
        git(self.engine, "commit", "--quiet", "-a", "-m", "no version")
        with self.assertRaises(PULL.PullRefused):
            PULL.pull_engine(self.engine)

    def test_a_remote_that_cannot_be_reached_is_refused_with_nothing_changed(self) -> None:
        before = self.head_of_engine()
        remove_folder(self.origin)
        with self.assertRaises(PULL.PullRefused):
            PULL.pull_engine(self.engine)
        self.assertEqual(self.head_of_engine(), before)

    def test_a_remote_with_no_stable_tag_is_refused(self) -> None:
        git(self.engine, "tag", "-d", "v0.8.0")
        git(self.origin, "tag", "-d", "v0.8.0")
        git(self.engine, "tag", "other-form")
        with self.assertRaises(PULL.PullRefused):
            PULL.pull_engine(self.engine)


if __name__ == "__main__":
    unittest.main()
