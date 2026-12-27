"""Which branches and worktrees the wrap offers to remove, which of them need a yes of their own, and the reason for each."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Mapping, Set

from .leftovers import path_key
from .repo_branches import BASE_NAMES
from .repo_git import git_or_none, short_name
from .repo_states import BranchState, Question, RepoState, WorktreeState

# CONSTANTS ---------------------------------------------------------------- #

IN_USE = "in use: it changed within the in-use time, and nothing shows that this session made it"
UNKNOWN_USE = "it was used within the in-use time, and no command or write of this session accounts for that"

# HELPERS ---------------------------------------------------------------- #


def commits_text(count: int) -> str:
    """Say how many commits are found nowhere else."""
    return f"{count} commit found nowhere else" if count == 1 else f"{count} commits found nowhere else"


# CORE - OBSTACLES ---------------------------------------------------------------- #


def protected_names(state: RepoState) -> Set[str]:
    """Give the names of the branches that are never offered: the base branch, the usual names of one, and the branch of the repo's own HEAD."""
    own_head = (git_or_none(state.common_folder, "symbolic-ref", "--quiet", "HEAD") or "").strip()
    return {*BASE_NAMES, state.base, state.base.partition("/")[2], short_name(own_head)}


def branch_obstacle(branch: BranchState, protected: Set[str]) -> str:
    """Say what speaks against the removal of a branch, besides a worktree that holds it, or give an empty text."""
    if branch.name in protected:
        return "the current or the base branch"
    if not branch.is_merged and not branch.is_gone:
        return "not finished: it is not merged, and its remote branch is not gone"
    if branch.is_in_use:
        return IN_USE
    return "its commits could not be counted" if branch.lone_commits is None else ""


def worktree_obstacle(worktree: WorktreeState, obstacles: Mapping[str, str], working_folders: Iterable[str]) -> str:
    """Say what speaks against the removal of a worktree, or give an empty text."""
    path = Path(path_key(worktree.path))
    if worktree.is_main:
        return "the main worktree" + (f", on no branch, with {commits_text(worktree.lone_commits)}" if worktree.lone_commits else "")
    if any(path in (Path(folder), *Path(folder).parents) for folder in working_folders):
        return "the session works in it"
    if worktree.is_locked:
        return "locked"
    if worktree.problem:
        return worktree.problem
    if worktree.is_in_use:
        return IN_USE
    if worktree.lone_commits is None:
        return "its commits could not be counted"
    if worktree.is_missing:
        return ""
    if worktree.changed or worktree.untracked:
        return "it has changed or untracked files"
    if not worktree.branch:
        return "it is on no branch"
    return f"its branch {worktree.branch} stays" if obstacles.get(worktree.branch, "unknown") else ""


# CORE - OFFERS ---------------------------------------------------------------- #


def describe_worktree(worktree: WorktreeState, obstacle: str) -> None:
    """Fill in whether the removal of a worktree is offered, whether it needs a yes of its own, and the reason."""
    worktree.is_offered = not obstacle
    doubts = []
    if worktree.is_missing and not worktree.is_own:
        doubts.append("it may have been moved by hand, and nothing shows that this session made it")
    if worktree.ignored:
        doubts.append("it has ignored files, which would be deleted")
    if worktree.lone_commits:
        doubts.append(commits_text(worktree.lone_commits))
    if worktree.has_unknown_use:
        doubts.append(UNKNOWN_USE)
    worktree.needs_own_yes = worktree.is_offered and bool(doubts)
    ground = "its folder is gone" if worktree.is_missing else f"clean, and its branch {worktree.branch} is finished"
    worktree.reason = obstacle or "; ".join([ground, *doubts])


def describe_branch(branch: BranchState, obstacle: str, base: str, risky_holder: str) -> None:
    """Fill in whether the removal of a branch is offered, whether it needs a yes of its own, as it does when a worktree that holds it needs one, and the reason."""
    branch.is_offered = not obstacle
    doubts = []
    if branch.lone_commits:
        doubts.append(commits_text(branch.lone_commits))
    if branch.remote_branch and not branch.is_own:
        doubts.append(f"it is still on the remote as {branch.remote_branch}, and nothing shows that this session made it")
    if branch.has_unknown_use:
        doubts.append(UNKNOWN_USE)
    if risky_holder:
        doubts.append(f"it goes only with the worktree {risky_holder}, which needs a yes of its own")
    branch.needs_own_yes = branch.is_offered and bool(doubts)
    ground = f"merged into {base}" if branch.is_merged else "its remote branch is gone"
    branch.reason = obstacle or "; ".join([ground, *doubts])


def settle_offers(state: RepoState, held: Mapping[str, List[WorktreeState]], question: Question) -> None:
    """Settle which branches and worktrees are offered. A worktree goes only with its branch, and a branch only when each worktree that holds it goes too."""
    protected = protected_names(state)
    obstacles = {branch.name: branch_obstacle(branch, protected) for branch in state.branches}
    for worktree in state.worktrees:
        describe_worktree(worktree, worktree_obstacle(worktree, obstacles, question.working_folders))
    for branch in state.branches:
        holders = held.get(branch.name, [])
        holder = next((worktree.path for worktree in holders if not worktree.is_offered), "")
        risky_holder = next((worktree.path for worktree in holders if worktree.needs_own_yes), "")
        describe_branch(branch, obstacles[branch.name] or (f"in use by the worktree {holder}" if holder else ""), state.base, risky_holder)
