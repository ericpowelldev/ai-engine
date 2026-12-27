"""Tests of wrap_text.py on made-up repos and leftovers: the group that each item is listed in, its marks, and what is cut."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

WRAP_FOLDER = Path(__file__).resolve().parents[3] / "features" / "wrap"

leftovers = import_module_file(WRAP_FOLDER / "leftovers.py")
repo_states = import_module_file(WRAP_FOLDER / "repo_states.py")
wrap_text = import_module_file(WRAP_FOLDER / "wrap_text.py")

SESSION = "aaaa-1111"
TRACES = leftovers.gather_traces(session_id=SESSION)
BranchState, RepoState, WorktreeState = repo_states.BranchState, repo_states.RepoState, repo_states.WorktreeState

# HELPERS ---------------------------------------------------------------- #


def lines_of(state, repos=(), most: int = 10) -> list:
    """Give the lines of a repo without their indent."""
    return [line.strip() for line in wrap_text.repo_lines(state, repos or [state], TRACES, most)]


# CORE - TESTS ---------------------------------------------------------------- #


class WrapTextTest(unittest.TestCase):
    def test_each_worktree_and_branch_stands_in_its_group_with_what_would_be_lost(self) -> None:
        state = RepoState("/shop", branch="main")
        state.worktrees = [
            WorktreeState("/shop", branch="main", reason="the main worktree"),
            WorktreeState("/clean", branch="done", is_offered=True, reason="clean"),
            WorktreeState("/ignored", branch="old", ignored=[".env", "cache/", "out/"], is_offered=True, needs_own_yes=True, reason="it has ignored files"),
        ]
        state.branches = [
            BranchState("done", "1" * 40, is_offered=True, reason="merged"),
            BranchState("lone", "2" * 40, lone_commits=1, is_offered=True, needs_own_yes=True, reason="one commit"),
        ]
        self.assertEqual(
            lines_of(state, most=2),
            [
                "Repo /shop: on branch main, no remote branch",
                "Offered for removal:",
                "worktree /clean (branch done): clean",
                "branch done: merged",
                "Needs a yes of its own to remove:",
                "worktree /ignored (branch old): it has ignored files; ignored: .env, cache/, and 1 more",
                f"branch lone: one commit; its last commit is {'2' * wrap_text.SHORT_COMMIT}",
                "Left alone:",
                "worktree /shop (branch main): the main worktree",
            ],
        )

    def test_uncommitted_files_are_split_by_whose_they_are_and_marked_with_their_state(self) -> None:
        top = f"/trees/{SESSION}"
        state = RepoState(top, branch="main", changed=[f"{top}/a.txt", f"{top}/b.txt"], staged=[f"{top}/a.txt"], untracked=[f"{top}/log-{SESSION}.txt"], nested_repos=[f"{top}/inner"])
        own, others = wrap_text.uncommitted_files(state, TRACES)
        self.assertEqual(own, [f"{top}/log-{SESSION}.txt (untracked)"])
        self.assertEqual(others, [f"{top}/a.txt (staged)", f"{top}/b.txt (changed)", f"{top}/inner/ (untracked, a git repository of its own)"])

    def test_the_branch_of_a_repo_and_its_problems_are_told_in_every_state(self) -> None:
        first = RepoState("/shop", branch="main", upstream="origin/main", ahead=2, behind=1, branches=[BranchState("topic", "1", is_gone=True, is_offered=True)])
        second = RepoState("/tree", branch="topic", upstream="origin/topic", shared_with="/shop")
        self.assertEqual(lines_of(first)[0], "Repo /shop: on branch main, 2 ahead of and 1 behind origin/main")
        self.assertEqual(lines_of(second, [first, second]), ["Repo /tree: on branch topic, its remote branch origin/topic is gone", "Branches and worktrees: shown under the repo /shop"])
        self.assertEqual(lines_of(RepoState("/broken", problem="git failed")), ["Repo /broken", "Problem: git failed"])
        self.assertEqual(lines_of(RepoState("/bare", is_bare=True, fetch_problem="offline")), ["Repo /bare: a repo with no working tree", "Fetch: offline"])
        self.assertEqual(lines_of(RepoState("/headless")), ["Repo /headless: on no branch"])

    def test_a_leftover_that_something_changed_later_is_marked_and_no_leftovers_are_told_in_one_line(self) -> None:
        own = [leftovers.Leftover("/tmp/a", 0.0, "here", "written", is_folder=True), leftovers.Leftover("/tmp/b", 0.0, "here", "written", is_changed_later=True)]
        lines = wrap_text.leftover_lines(leftovers.Leftovers(own=own), 10)
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[1].strip().startswith("/tmp/a/ (here"))
        self.assertEqual(["a yes of its own" in line for line in lines[1:]], [False, True])
        self.assertEqual(len(wrap_text.leftover_lines(leftovers.Leftovers(), 10)), 1)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
