"""What the wrap knows of a git repo: the state of the repo, of its branches, and of its worktrees, and the question that they are read for."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .leftovers import SessionTraces

# TYPES ---------------------------------------------------------------- #


@dataclass
class CommitState:
    """One commit: its short name, its subject, its author, when it was made, and whether that was before the session began or by another author than the one that git takes for the repo."""

    commit: str
    subject: str
    author: str
    made: float
    is_earlier: bool = False
    is_by_another: bool = False


@dataclass
class BranchState:
    """One local branch: whether it is finished, the branch that a remote still has of it, how many of its commits are found nowhere else, when it was last used, whether a use within the in-use time is not known as the session's, and whether its removal is offered, with the reason."""

    name: str
    commit: str
    upstream: str = ""
    is_merged: bool = False
    is_gone: bool = False
    remote_branch: str = ""
    lone_commits: Optional[int] = 0
    worktrees: List[str] = field(default_factory=list)
    last_used: Optional[float] = None
    is_own: bool = False
    is_in_use: bool = True
    has_unknown_use: bool = False
    is_offered: bool = False
    needs_own_yes: bool = False
    reason: str = ""


@dataclass
class WorktreeState:
    """One worktree: its branch, or none, its changed, untracked, and ignored files, how many of its commits are found nowhere else, when it was last used, whether a use within the in-use time is not known as the session's, and whether its removal is offered, with the reason."""

    path: str
    commit: str = ""
    branch: str = ""
    is_main: bool = False
    is_locked: bool = False
    is_missing: bool = False
    changed: List[str] = field(default_factory=list)
    untracked: List[str] = field(default_factory=list)
    ignored: List[str] = field(default_factory=list)
    lone_commits: Optional[int] = 0
    last_used: Optional[float] = None
    is_own: bool = False
    is_in_use: bool = True
    has_unknown_use: bool = False
    is_offered: bool = False
    needs_own_yes: bool = False
    problem: str = ""
    reason: str = ""


@dataclass
class RepoState:
    """One repo, or one worktree of it that the session touched: the state of its branch and its files, by absolute path, the commits that a push would send with a note on where they would go, the commits that only a HEAD on no branch has, and the branches and worktrees that all of its worktrees share. A repo that git cannot read has only a problem."""

    top: str
    common_folder: str = ""
    problem: str = ""
    fetch_problem: str = ""
    is_bare: bool = False
    branch: str = ""
    upstream: str = ""
    ahead: int = 0
    behind: int = 0
    push_commits: List[CommitState] = field(default_factory=list)
    push_note: str = ""
    lone_commits: List[CommitState] = field(default_factory=list)
    changed: List[str] = field(default_factory=list)
    staged: List[str] = field(default_factory=list)
    untracked: List[str] = field(default_factory=list)
    nested_repos: List[str] = field(default_factory=list)
    base: str = ""
    branches: List[BranchState] = field(default_factory=list)
    worktrees: List[WorktreeState] = field(default_factory=list)
    shared_with: str = ""


@dataclass(frozen=True)
class Question:
    """What the state is read for: the proof of what the session made, the time since which a change counts as use, and the folders that the session works in."""

    traces: SessionTraces
    in_use_since: float
    working_folders: Tuple[str, ...]
