"""The lines in which the wrap prints a session's repos, the files that it wrote, and the leftovers. A list is cut at a number of lines and counts what it leaves out, and a list with nothing in it is left out."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import time
from typing import Iterable, List, Sequence, Tuple

from .leftovers import Leftover, Leftovers, SessionTraces, is_changed_after_session
from .repo_states import BranchState, CommitState, RepoState, WorktreeState

# CONSTANTS ---------------------------------------------------------------- #

INDENT = "  "
SHORT_COMMIT = 12

CHANGED_LATER_MARK = "; something else changed it later, so it needs a yes of its own"
OLDER_MARK = "; it was there before this session first wrote to it, so it needs a yes of its own"
EARLIER_MARK = "; made before this session began"
OTHER_AUTHOR_MARK = "; by another author than the repo's own"

# HELPERS ---------------------------------------------------------------- #


def stamp(seconds: float) -> str:
    """Write a time in local time to the second."""
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(seconds))


def cut(items: Sequence[str], most: int) -> List[str]:
    """Give the first items of a list, and a last one that counts the rest."""
    return [*items[:most], *([f"and {len(items) - most} more"] if len(items) > most else [])]


def listed(title: str, items: Sequence[str], most: int) -> List[str]:
    """Give the lines of a titled list, or none when it has no items."""
    return [f"{title}:", *indented(cut(items, most))] if items else []


def indented(lines: Iterable[str]) -> List[str]:
    """Give lines one step further in."""
    return [INDENT + line for line in lines]


# CORE - REPO FILES ---------------------------------------------------------------- #


def uncommitted_files(state: RepoState, traces: SessionTraces) -> Tuple[List[str], List[str]]:
    """Give the lines of the uncommitted files that are the session's own, and those of the others, each with its state, and with a mark on an own one that something changed after the session."""
    staged = set(state.staged)
    marked = [(path, "staged" if path in staged else "changed") for path in state.changed]
    marked += [(path, "untracked") for path in state.untracked]
    own: List[str] = []
    others: List[str] = []
    for path, mark in marked:
        is_own = traces.wrote(path) or traces.is_in_name(path[len(state.top) :])
        later = CHANGED_LATER_MARK if is_changed_after_session(traces, path, state.top) else ""
        (own if is_own else others).append(f"{path} ({mark}){later}")
    others += [f"{path}/ (untracked, a git repository of its own)" for path in state.nested_repos]
    return own, others


# CORE - COMMITS ---------------------------------------------------------------- #


def commit_line(commit: CommitState) -> str:
    """Give the line of a commit, with a mark on one that is older than the session and on one by another author."""
    marks = (EARLIER_MARK if commit.is_earlier else "") + (OTHER_AUTHOR_MARK if commit.is_by_another else "")
    return f"{commit.commit} {commit.subject} ({commit.author}, {stamp(commit.made)}){marks}"


def commit_lines(state: RepoState, most: int) -> List[str]:
    """Give the commits that a push would send, with where it goes when that is not plain, and those that only a HEAD on no branch has."""
    return [
        *listed("Commits to push", [commit_line(commit) for commit in state.push_commits], most),
        *([f"Push: {state.push_note}"] if state.push_note else []),
        *listed("Commits on no branch, found nowhere else", [commit_line(commit) for commit in state.lone_commits], most),
    ]


# CORE - REPO REMOVALS ---------------------------------------------------------------- #


def worktree_line(worktree: WorktreeState, most: int) -> str:
    """Give the line of a worktree, with the ignored files that its removal would delete."""
    branch = f" (branch {worktree.branch})" if worktree.branch else ""
    ignored = f"; ignored: {', '.join(cut(worktree.ignored, most))}" if worktree.needs_own_yes and worktree.ignored else ""
    return f"worktree {worktree.path}{branch}: {worktree.reason}{ignored}"


def branch_line(branch: BranchState) -> str:
    """Give the line of a branch, with its last commit when it needs a yes of its own."""
    last = f"; its last commit is {branch.commit[:SHORT_COMMIT]}" if branch.needs_own_yes else ""
    return f"branch {branch.name}: {branch.reason}{last}"


def removal_lines(state: RepoState, most: int) -> List[str]:
    """Give the lists of the worktrees and branches that are offered, that need a yes of their own, and that are left alone, a worktree before its branch."""
    found = [(item, worktree_line(item, most)) for item in state.worktrees] + [(item, branch_line(item)) for item in state.branches]
    return [
        *listed("Offered for removal", [line for item, line in found if item.is_offered and not item.needs_own_yes], most),
        *listed("Needs a yes of its own to remove", [line for item, line in found if item.needs_own_yes], most),
        *listed("Left alone", [line for item, line in found if not item.is_offered], most),
    ]


# CORE - REPOS ---------------------------------------------------------------- #


def branch_text(state: RepoState, branches: Iterable[BranchState]) -> str:
    """Say which branch a repo is on, and how it stands to its remote branch."""
    if state.is_bare:
        return "a repo with no working tree"
    if not state.branch:
        return "on no branch"
    if not state.upstream:
        remote = "no remote branch"
    elif any(branch.name == state.branch and branch.is_gone for branch in branches):
        remote = f"its remote branch {state.upstream} is gone"
    else:
        remote = f"{state.ahead} ahead of and {state.behind} behind {state.upstream}"
    return f"on branch {state.branch}, {remote}"


def repo_lines(state: RepoState, repos: Sequence[RepoState], traces: SessionTraces, most: int) -> List[str]:
    """Give the lines of one repo: its branch, its commits that are not pushed, its uncommitted files, and what can be removed. Of the repos, one can be the repo that this one shares its branches with."""
    branches = next((repo.branches for repo in repos if repo.top == state.shared_with), state.branches)
    own, others = uncommitted_files(state, traces)
    lines = [f"Problem: {state.problem}"] if state.problem else []
    if state.fetch_problem:
        lines.append(f"Fetch: {state.fetch_problem}")
    lines += commit_lines(state, most)
    lines += listed("Uncommitted, this session's own", own, most)
    lines += listed("Uncommitted, not known as this session's own", others, most)
    if state.shared_with:
        lines.append(f"Branches and worktrees: shown under the repo {state.shared_with}")
    lines += removal_lines(state, most)
    is_read = state.branch or state.is_bare or not state.problem
    return [f"Repo {state.top}" + (f": {branch_text(state, branches)}" if is_read else ""), *indented(lines)]


# CORE - WRITTEN FILES ---------------------------------------------------------------- #


def written_lines(paths: Sequence[str], most: int) -> List[str]:
    """Give the list of the files that the agent wrote, with a count of those that are gone."""
    there = [path for path in paths if os.path.lexists(path)]
    gone = len(paths) - len(there)
    title = "Files that the agent wrote" + (f", besides {gone} that no longer exist" if gone else "")
    return listed(title, there, most) or [f"{title}: none"]


# CORE - LEFTOVERS ---------------------------------------------------------------- #


def leftover_line(item: Leftover) -> str:
    """Give the line of a leftover, with a mark on one that something changed after the session, and on one that was there before it."""
    marks = (CHANGED_LATER_MARK if item.is_changed_later else "") + (OLDER_MARK if item.is_older else "")
    return f"{item.path}{'/' if item.is_folder else ''} ({item.place}, {stamp(item.modified)}): {item.reason}{marks}"


def leftover_lines(found: Leftovers, most: int) -> List[str]:
    """Give the four lists of the leftovers."""
    groups = [
        ("Leftovers, this session's own", found.own),
        ("Leftovers known only from a command, each needs a yes of its own", found.from_command),
        ("Leftovers of others, unused", found.unused),
        ("Leftovers left alone", found.left_alone),
    ]
    return [line for title, items in groups for line in listed(title, [leftover_line(item) for item in items], most)] or ["Leftovers: none"]
