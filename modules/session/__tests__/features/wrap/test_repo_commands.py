"""Tests of repo_commands.py: which commands make a branch or a worktree, and which only list, switch to, or remove one."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

WRAP_FOLDER = Path(__file__).resolve().parents[3] / "features" / "wrap"

leftovers = import_module_file(WRAP_FOLDER / "leftovers.py")
repo_commands = import_module_file(WRAP_FOLDER / "repo_commands.py")

# CORE - TESTS ---------------------------------------------------------------- #


class RepoCommandsTest(unittest.TestCase):
    def made(self, text: str) -> tuple:
        """Give the branches and the worktrees that a command makes, in the form in which commands are compared."""
        names = repo_commands.made_names([leftovers.name_form(text)])
        return names.branches, names.worktrees

    def test_a_command_that_makes_a_branch_gives_its_name_alone(self) -> None:
        for text in ("git checkout -b topic main", "git checkout -B topic", "cd x && git -C ../shop switch --create topic", "git switch -C 'topic' other", "if git branch topic other 2>/dev/null; then echo made; fi", "KEY=1 git branch --force topic"):
            with self.subTest(text=text):
                self.assertEqual(self.made(text), ({"topic"}, set()))

    def test_a_command_that_lists_switches_or_removes_makes_nothing(self) -> None:
        for text in ("git branch", "git branch --list topic", "git branch -vv topic", "git branch -d topic", "git branch -D topic", "git branch -m old topic", "git checkout topic", "git switch topic", "git worktree list", "git worktree remove ../topic", "echo git branch topic", "git log topic", "git 'branch"):
            with self.subTest(text=text):
                self.assertEqual(self.made(text), (set(), set()))

    def test_a_new_worktree_gives_its_folder_and_only_a_new_branch(self) -> None:
        cases = {
            "git worktree add ../tree -b topic main": ({"topic"}, {"tree", "topic"}),
            "git worktree add --reason 'a test' -B topic ../tree/": ({"topic"}, {"tree", "topic"}),
            "git worktree add ../tree": ({"tree"}, {"tree"}),
            "git worktree add ../tree topic": (set(), {"tree"}),
            "git worktree add --detach ../tree": (set(), {"tree"}),
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(self.made(text), expected)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
