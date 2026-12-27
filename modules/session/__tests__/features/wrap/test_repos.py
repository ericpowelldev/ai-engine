"""Tests of repos.py, and of the files that it reads a repo with, on real git repos in a temporary folder, with a folder as their remote. The repos are made now, and what is in use gets a time after the in-use time, which lies ahead of now."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.features.entry.scripts.temporary_git import commit_all, git, git_environment, make_repository
from baseline.features.modules.module_code import import_module_file
from lib.names.system_paths import same_path
from lib.transcripts.model import Command, Thread

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]

leftovers = import_module_file(MODULE_FOLDER / "features" / "wrap" / "leftovers.py")
repo_git = import_module_file(MODULE_FOLDER / "features" / "wrap" / "repo_git.py")
repos = import_module_file(MODULE_FOLDER / "features" / "wrap" / "repos.py")

SESSION = "aaaa-1111"
NO_TRACES = leftovers.gather_traces(session_id=SESSION)

# HELPERS ---------------------------------------------------------------- #


class RepoTestCase(unittest.TestCase):
    """A test with a temporary folder, a git that reads no settings of the machine, and an in-use time ahead of now."""

    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(os.path.realpath(temporary.name))
        cls.environment = git_environment(cls.root)
        patcher = mock.patch.dict(os.environ, cls.environment)
        patcher.start()
        cls.addClassCleanup(patcher.stop)
        cls.now = float(int(time.time()))
        cls.in_use_since = cls.now + 10_000
        cls.fresh = cls.in_use_since + 1_000

    @classmethod
    def git(cls, folder: Path, *arguments: str, moment: float = None) -> str:
        """Run git in a folder, at the given time by git's own records."""
        dated = {"GIT_COMMITTER_DATE": f"@{int(moment)} +0000"} if moment else {}
        return git(folder, *arguments, environment={**cls.environment, **dated})

    @classmethod
    def commit(cls, folder: Path, name: str) -> str:
        """Commit a new file in a repo and give the commit."""
        (folder / name).write_text(name, encoding="utf-8")
        return commit_all(folder, cls.environment)

    @classmethod
    def make_repo(cls, name: str) -> Path:
        """Make a repo with one commit."""
        folder = cls.root / name
        make_repository(folder, cls.environment)
        cls.commit(folder, "first.txt")
        return folder

    @classmethod
    def read(cls, *paths, traces=NO_TRACES, working=None, fetch=None) -> list:
        """Read the repos of some paths."""
        return repos.read_repos([str(path) for path in paths], traces, cls.in_use_since, [str(working or paths[0])], fetch)


# CORE - TESTS OF A BUSY REPO ---------------------------------------------------------------- #


class BusyRepoTest(RepoTestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.remote = cls.root / "remote.git"
        cls.work = cls.root / "wörk one"
        cls.trees = cls.root / "trees"
        first = cls.make_repo("source")
        (first / ".gitignore").write_text(".env\n", encoding="utf-8")
        cls.commit(first, "second.txt")
        cls.git(cls.root, "clone", "--quiet", "--bare", str(first), str(cls.remote))
        cls.git(cls.root, "clone", "--quiet", str(cls.remote), str(cls.work))
        cls.make_branches()
        cls.make_worktrees()
        cls.change_files()
        cls.fetched = []
        cls.state = cls.read(cls.work / "gone" / "file.txt", working=cls.work, fetch=lambda top: cls.fetched.append(top) or repos.fetch_and_prune(top))[0]
        cls.branches = {branch.name: branch for branch in cls.state.branches}
        cls.worktrees = {Path(worktree.path).name: worktree for worktree in cls.state.worktrees}

    @classmethod
    def make_branches(cls) -> None:
        """Make branches in each state, all but the fresh ones last used now."""
        for name in ("merged", "fix/tëst", f"mine-{SESSION}"):
            cls.git(cls.work, "branch", name)
        cls.git(cls.work, "branch", "fresh-empty", moment=cls.fresh)
        cls.git(cls.work, "branch", f"fresh-{SESSION}", moment=cls.fresh)
        cls.git(cls.work, "switch", "--quiet", "--create", "switched")
        cls.git(cls.work, "switch", "--quiet", "main", moment=cls.fresh)
        cls.git(cls.work, "switch", "--quiet", "--create", "open")
        cls.commit(cls.work, "open.txt")
        cls.git(cls.work, "switch", "--quiet", "--create", "gone", "main")
        cls.commit(cls.work, "gone.txt")
        cls.git(cls.work, "branch", "twin")
        cls.git(cls.work, "push", "--quiet", "--set-upstream", "origin", "gone", "twin")
        cls.git(cls.remote, "branch", "-D", "gone", "twin")
        cls.git(cls.work, "switch", "--quiet", "main")

    @classmethod
    def make_worktrees(cls) -> None:
        """Make worktrees in each state, each on a new branch of its own name with no commits of its own."""
        for name in ("clean", "ignored", "used", "locked", "missing", "dirty", "holder"):
            cls.git(cls.work, "worktree", "add", "--quiet", str(cls.trees / name), "-b", f"tree-{name}")
        cls.git(cls.work, "worktree", "add", "--quiet", str(cls.trees / "new"), "-b", "tree-new", moment=cls.fresh)
        cls.git(cls.work, "worktree", "add", "--quiet", "--detach", str(cls.trees / "detached"))
        for name in ("ignored", "used"):
            (cls.trees / name / ".env").write_text("made up", encoding="utf-8")
        os.utime(cls.trees / "used" / ".env", (cls.fresh, cls.fresh))
        cls.git(cls.work, "worktree", "lock", str(cls.trees / "locked"))
        shutil.rmtree(cls.trees / "missing")
        (cls.trees / "dirty" / "new.txt").write_text("made up", encoding="utf-8")
        make_repository(cls.trees / "holder" / ".env", cls.environment)

    @classmethod
    def change_files(cls) -> None:
        """Leave the main worktree with a commit to push, and with staged, changed, renamed, and untracked files and an untracked repo."""
        cls.commit(cls.work, "third.txt")
        (cls.work / "third.txt").write_text("changed", encoding="utf-8")
        cls.git(cls.work, "mv", "second.txt", "renämed file.txt")
        (cls.work / "neu es.txt").write_text("made up", encoding="utf-8")
        make_repository(cls.work / "nested", cls.environment)
        cls.commit(cls.work / "nested", "a.txt")

    def test_the_branch_the_files_and_what_a_push_would_send(self) -> None:
        state = self.state
        self.assertEqual((state.problem, state.fetch_problem, state.branch, state.upstream, state.ahead, state.behind), ("", "", "main", "origin/main", 1, 0))
        self.assertTrue(same_path(os.path.realpath(state.top), str(self.work)))
        self.assertEqual(len(state.push_commits), 1)
        self.assertTrue(state.push_commits[0].endswith(" a change"))
        self.assertEqual(state.changed, [f"{state.top}/renämed file.txt", f"{state.top}/third.txt"])
        self.assertEqual(state.staged, [f"{state.top}/renämed file.txt"])
        self.assertEqual((state.untracked, state.nested_repos), ([f"{state.top}/neu es.txt"], [f"{state.top}/nested"]))

    def test_the_fetch_runs_once_and_shows_the_branches_whose_remote_branch_is_gone(self) -> None:
        self.assertEqual(self.fetched, [self.state.top])
        self.assertEqual({name for name, branch in self.branches.items() if branch.is_gone}, {"gone", "twin"})

    def test_only_finished_branches_that_nobody_uses_are_offered(self) -> None:
        offered = {name for name, branch in self.branches.items() if branch.is_offered and not branch.worktrees}
        self.assertEqual(offered, {"merged", "fix/tëst", f"mine-{SESSION}", f"fresh-{SESSION}", "gone", "twin"})
        self.assertEqual({name for name, branch in self.branches.items() if branch.is_in_use}, {"fresh-empty", "main", "switched", "tree-new"})
        self.assertEqual(self.state.base, "origin/main")
        self.assertIn("base", self.branches["main"].reason)

    def test_commits_that_only_branches_on_the_list_have_need_a_yes_for_each(self) -> None:
        self.assertEqual({name: branch.lone_commits for name, branch in self.branches.items() if branch.needs_own_yes}, {"gone": 1, "twin": 1})

    def test_only_clean_or_missing_worktrees_that_nobody_uses_are_offered(self) -> None:
        self.assertEqual({name for name, worktree in self.worktrees.items() if worktree.is_offered}, {"clean", "ignored", "missing"})
        self.assertEqual({name for name, worktree in self.worktrees.items() if worktree.is_in_use and not worktree.is_main}, {"new", "used"})
        self.assertEqual(self.worktrees["holder"].problem, leftovers.HOLDS_REPO)
        self.assertEqual(self.worktrees["dirty"].untracked, ["new.txt"])

    def test_a_worktree_with_ignored_files_names_them_and_needs_a_yes_of_its_own(self) -> None:
        self.assertEqual(self.worktrees["ignored"].ignored, [".env"])
        self.assertEqual({name for name, worktree in self.worktrees.items() if worktree.needs_own_yes}, {"ignored"})

    def test_a_branch_goes_only_with_the_worktree_that_has_it(self) -> None:
        offered = {name for name, branch in self.branches.items() if branch.is_offered and branch.worktrees}
        self.assertEqual(offered, {"tree-clean", "tree-ignored", "tree-missing"})
        self.assertIn(self.worktrees["locked"].path, self.branches["tree-locked"].reason)

    def test_the_worktree_that_the_session_works_in_is_not_offered_and_shares_the_repos_state(self) -> None:
        clean = self.trees / "clean"
        first, second = self.read(self.work, clean, working=clean / "sub")
        self.assertEqual((second.shared_with, second.branch, second.branches, second.worktrees), (first.top, "tree-clean", [], []))
        worktree = next(worktree for worktree in first.worktrees if Path(worktree.path).name == "clean")
        self.assertFalse(worktree.is_offered)


# CORE - TESTS OF SINGLE CASES ---------------------------------------------------------------- #


class SingleRepoTest(RepoTestCase):
    def branch_of(self, state, name: str):
        """Give one branch of a repo's state."""
        return next(branch for branch in state.branches if branch.name == name)

    def test_a_fresh_branch_and_worktree_that_a_command_of_the_session_made_are_its_own(self) -> None:
        work = self.make_repo("made")
        for name in ("tree", "stranger"):
            self.git(work, "worktree", "add", "--quiet", str(self.root / f"made-{name}"), "-b", f"feature/{name}", moment=self.fresh)
            record = work / ".git" / "worktrees" / f"made-{name}"
            for part in ("commondir", "index"):
                os.utime(record / part, (self.fresh, self.fresh))
        commands = [Command("git log feature/stranger", "shell", 1, self.fresh), Command("cd x && git worktree add ../made-tree -b feature/tree", "shell", 1, self.fresh - 5)]
        state = self.read(work, traces=leftovers.gather_traces([Thread("main", commands=commands)], SESSION, 1.0))[0]
        self.assertEqual([worktree.is_offered for worktree in state.worktrees], [False, False, True])
        self.assertEqual((self.branch_of(state, "feature/tree").is_offered, self.branch_of(state, "feature/stranger").is_offered), (True, False))

    def test_a_missing_worktree_on_no_branch_whose_commits_would_be_lost_needs_a_yes_of_its_own(self) -> None:
        work = self.make_repo("detached")
        tree = self.root / "detached-tree"
        self.git(work, "worktree", "add", "--quiet", "--detach", str(tree))
        self.commit(tree, "lone.txt")
        shutil.rmtree(tree)
        worktree = self.read(work)[0].worktrees[1]
        self.assertEqual((worktree.is_missing, worktree.lone_commits, worktree.is_offered, worktree.needs_own_yes), (True, 1, True, True))

    def test_a_worktree_whose_folder_is_replaced_or_out_of_reach_is_not_offered(self) -> None:
        work = self.make_repo("moved")
        for name in ("moved-replaced", "away/moved-tree"):
            self.git(work, "worktree", "add", "--quiet", str(self.root / name), "-b", Path(name).name)
        (self.root / "moved-replaced" / ".git").unlink()
        shutil.rmtree(self.root / "away")
        worktrees = self.read(work)[0].worktrees[1:]
        self.assertEqual([worktree.is_offered for worktree in worktrees], [False, False])
        self.assertTrue(all(worktree.problem for worktree in worktrees))

    def test_a_branch_that_a_worktree_is_rebasing_stays(self) -> None:
        work = self.make_repo("rebasing")
        self.git(work, "branch", "held")
        (work / ".git" / "rebase-merge").mkdir()
        (work / ".git" / "rebase-merge" / "head-name").write_text("refs/heads/held\n", encoding="utf-8")
        self.assertFalse(self.branch_of(self.read(work)[0], "held").is_offered)

    def test_a_change_that_git_was_told_to_overlook_keeps_a_worktree(self) -> None:
        work = self.make_repo("hidden")
        tree = self.root / "hidden-tree"
        self.git(work, "worktree", "add", "--quiet", str(tree), "-b", "hidden-tree")
        self.git(tree, "update-index", "--skip-worktree", "first.txt")
        worktree = self.read(work)[0].worktrees[1]
        self.assertEqual((worktree.changed, worktree.is_offered), (["first.txt"], False))

    def test_a_branch_without_a_log_is_judged_by_its_reference(self) -> None:
        work = self.make_repo("unlogged")
        self.git(work, "branch", "loose")
        self.git(work, "branch", "packed")
        for name in ("loose", "packed"):
            (work / ".git" / "logs" / "refs" / "heads" / name).unlink()
        self.assertTrue(self.branch_of(self.read(work)[0], "loose").is_offered)
        os.utime(work / ".git" / "refs" / "heads" / "loose", (self.fresh, self.fresh))
        self.assertTrue(self.branch_of(self.read(work)[0], "loose").is_in_use)
        self.git(work, "pack-refs", "--all")
        os.utime(work / ".git" / "packed-refs", (self.fresh, self.fresh))
        self.assertTrue(self.branch_of(self.read(work)[0], "packed").is_in_use)

    def test_without_a_base_no_branch_is_merged(self) -> None:
        work = self.make_repo("baseless")
        self.git(work, "branch", "--move", "main", "trunk")
        self.git(work, "branch", "same")
        state = self.read(work)[0]
        self.assertEqual((state.base, [branch.is_merged or branch.is_offered for branch in state.branches]), ("", [False, False]))

    def test_no_commits_a_detached_head_and_a_bare_repo_are_read(self) -> None:
        empty = self.root / "empty"
        make_repository(empty, self.environment)
        (empty / "new.txt").write_text("made up", encoding="utf-8")
        detached = self.make_repo("headless")
        self.git(detached, "checkout", "--quiet", "--detach")
        bare = self.root / "bare.git"
        self.git(self.root, "clone", "--quiet", "--bare", str(detached), str(bare))
        states = self.read(empty, detached, bare / "refs")
        self.assertEqual([(state.problem, state.branch, state.push_commits, state.is_bare) for state in states], [("", "main", [], False), ("", "", [], False), ("", "", [], True)])
        self.assertEqual([len(states[0].untracked), len(states[0].branches), len(states[2].branches)], [1, 0, 1])
        self.assertFalse(any(branch.is_offered for state in states for branch in state.branches))

    def test_a_branch_never_pushed_shows_the_commits_that_no_remote_has(self) -> None:
        origin = self.make_repo("origin")
        work = self.root / "unpushed"
        self.git(self.root, "clone", "--quiet", str(origin), str(work))
        self.git(work, "switch", "--quiet", "--create", "topic")
        self.commit(work, "a.txt")
        self.commit(work, "b.txt")
        state = self.read(work)[0]
        self.assertEqual((state.upstream, len(state.push_commits)), ("", 2))

    def test_a_broken_repo_and_a_folder_outside_of_every_repo(self) -> None:
        broken = self.make_repo("broken")
        (broken / ".git" / "index").write_bytes(b"no index")
        headless = self.root / "no-head"
        (headless / ".git").mkdir(parents=True)
        outside = self.root / "outside"
        outside.mkdir()
        states = self.read(broken, headless, outside)
        self.assertEqual([(bool(state.problem), "\n" in state.problem, state.branches) for state in states], [(True, False, [])] * 2)

    def test_a_fetch_that_fails_is_one_line_and_the_state_is_still_read(self) -> None:
        work = self.make_repo("offline")
        self.git(work, "remote", "add", "origin", str(self.root / "nowhere"))
        state = self.read(work, fetch=repos.fetch_and_prune)[0]
        self.assertTrue(state.fetch_problem)
        self.assertNotIn("\n", state.fetch_problem)
        self.assertEqual((state.problem, state.branch), ("", "main"))

    def test_a_fetch_that_would_delete_local_branches_or_tags_is_not_made(self) -> None:
        origin = self.make_repo("mirrored")
        work = self.root / "mirror"
        self.git(self.root, "clone", "--quiet", str(origin), str(work))
        self.git(work, "branch", "local-only")
        self.git(work, "tag", "local-tag")
        self.git(work, "config", "fetch.pruneTags", "true")
        self.assertEqual(repos.fetch_and_prune(str(work)), "")
        self.assertEqual(self.git(work, "tag"), "local-tag")
        self.git(work, "config", "--add", "remote.origin.fetch", "+refs/heads/*:refs/heads/*")
        self.assertTrue(repos.fetch_and_prune(str(work)))
        self.assertIn("local-only", self.git(work, "branch"))

    def test_a_failure_shows_no_login_and_a_slow_call_ends(self) -> None:
        login = "someone:secret@"
        line = repo_git.failure_line(["fetch"], f"fatal: unable to access 'https://{login}example.com/x.git'")
        self.assertIn("example.com/x.git", line)
        self.assertNotIn(login, line)
        with self.assertRaises(repo_git.GitError):
            repo_git.call_git(str(self.root), ["version"], seconds=0)


if __name__ == "__main__":
    unittest.main()
