"""Tests of wrap_text.py on made-up repos and leftovers: the group that each item is listed in, its marks, and what is cut."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file
from lib.transcripts.model import Command, Thread, WrittenFile

# CONSTANTS ---------------------------------------------------------------- #

WRAP_FOLDER = Path(__file__).resolve().parents[3] / "features" / "wrap"

leftovers = import_module_file(WRAP_FOLDER / "leftovers.py")
repo_states = import_module_file(WRAP_FOLDER / "repo_states.py")
wrap_text = import_module_file(WRAP_FOLDER / "wrap_text.py")

SESSION = "aaaa-1111"
TRACES = leftovers.gather_traces(session_id=SESSION)
BranchState, CommitState, RepoState, WorktreeState = repo_states.BranchState, repo_states.CommitState, repo_states.RepoState, repo_states.WorktreeState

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

    def test_an_uncommitted_file_that_something_changed_or_removed_after_the_session_wrote_it_is_marked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo, now = Path(os.path.realpath(temporary)).as_posix(), time.time()
            long_before = now - 2 * leftovers.COMMAND_SECONDS
            for name in ("changed.txt", "known.txt", "src-command.txt"):
                Path(repo, name).write_text("made up", encoding="utf-8")
            moments = {"changed.txt": long_before, "known.txt": now, "src-command.txt": long_before, "gone.txt": long_before, "removed.txt": long_before}
            writes = [WrittenFile(f"{repo}/{name}", "write", 1, moment) for name, moment in moments.items()]
            commands = [Command(text, "shell", 1, now) for text in ("sed -i s/a/b/ src-command.txt", "rm removed.txt", "git status gone.txt.bak")]
            traces = leftovers.gather_traces([Thread("main", written_files=writes, commands=commands)], SESSION, 1.0)
            own, others = wrap_text.uncommitted_files(RepoState(repo, changed=[f"{repo}/{name}" for name in moments]), traces)
        self.assertEqual((len(own), others), (len(moments), []))
        self.assertEqual([line for line in own if "a yes of its own" in line], [f"{repo}/{name} (changed){wrap_text.CHANGED_LATER_MARK}" for name in ("changed.txt", "gone.txt")])

    def test_the_commits_of_a_repo_have_their_author_and_time_and_the_marks_that_apply(self) -> None:
        commits = [CommitState("a1", "new", "Baker", 0.0), CommitState("b2", "old", "Other", 0.0, is_earlier=True, is_by_another=True)]
        lines = lines_of(RepoState("/shop", branch="main", push_commits=commits, push_note="it would go away", lone_commits=commits[:1]))
        first = f"a1 new (Baker, {wrap_text.stamp(0.0)})"
        marked = f"b2 old (Other, {wrap_text.stamp(0.0)}){wrap_text.EARLIER_MARK}{wrap_text.OTHER_AUTHOR_MARK}"
        self.assertEqual(lines[1:], ["Commits to push:", first, marked, "Push: it would go away", "Commits on no branch, found nowhere else:", first])

    def test_the_branch_of_a_repo_and_its_problems_are_told_in_every_state(self) -> None:
        first = RepoState("/shop", branch="main", upstream="origin/main", ahead=2, behind=1, branches=[BranchState("topic", "1", is_gone=True, is_offered=True)])
        second = RepoState("/tree", branch="topic", upstream="origin/topic", shared_with="/shop")
        self.assertEqual(lines_of(first)[0], "Repo /shop: on branch main, 2 ahead of and 1 behind origin/main")
        self.assertEqual(lines_of(second, [first, second]), ["Repo /tree: on branch topic, its remote branch origin/topic is gone", "Branches and worktrees: shown under the repo /shop"])
        self.assertEqual(lines_of(RepoState("/broken", problem="git failed")), ["Repo /broken", "Problem: git failed"])
        self.assertEqual(lines_of(RepoState("/bare", is_bare=True, fetch_problem="offline")), ["Repo /bare: a repo with no working tree", "Fetch: offline"])
        self.assertEqual(lines_of(RepoState("/headless")), ["Repo /headless: on no branch"])

    def test_a_leftover_that_something_changed_later_or_that_was_there_before_is_marked_and_no_leftovers_are_told_in_one_line(self) -> None:
        own = [leftovers.Leftover("/tmp/a", 0.0, "here", "written", is_folder=True), leftovers.Leftover("/tmp/b", 0.0, "here", "written", is_changed_later=True)]
        own.append(leftovers.Leftover("/tmp/c", 0.0, "here", "written", is_older=True))
        lines = wrap_text.leftover_lines(leftovers.Leftovers(own=own), 10)
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[1].strip().startswith("/tmp/a/ (here"))
        self.assertEqual(["a yes of its own" in line for line in lines[1:]], [False, True, True])
        self.assertEqual(len(wrap_text.leftover_lines(leftovers.Leftovers(), 10)), 1)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
