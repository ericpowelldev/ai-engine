"""The state of one working tree of a repo: its branch, what a push would send, and its changed, untracked, and ignored files."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .repo_git import GitError, call_git, git_lines, git_or_none
from .repo_states import RepoState

# TYPES ---------------------------------------------------------------- #


@dataclass
class Status:
    """What `git status` says of one working tree, with the files by their path from its top."""

    branch: str = ""
    upstream: str = ""
    ahead: int = 0
    behind: int = 0
    changed: List[str] = field(default_factory=list)
    staged: List[str] = field(default_factory=list)
    untracked: List[str] = field(default_factory=list)
    ignored: List[str] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

# How many fields stand before the path in each kind of line of the status, and the kind that a second path follows.
STATUS_FIELDS = {"1": 8, "2": 9, "u": 10}
RENAMED_KIND = "2"
DETACHED_NAME = "(detached)"

# CORE - STATUS ---------------------------------------------------------------- #


def read_status_header(status: Status, words: List[str]) -> None:
    """Read one line of the status that tells of the branch."""
    if words[0] == "branch.head":
        status.branch = "" if words[1] == DETACHED_NAME else words[1]
    elif words[0] == "branch.upstream":
        status.upstream = words[1]
    elif words[0] == "branch.ab":
        status.ahead, status.behind = abs(int(words[1])), abs(int(words[2]))


def parse_status(text: str) -> Status:
    """Read the output of `git status` in its second form, with a zero byte after each line and each path."""
    status = Status()
    records = iter(text.split("\0"))
    for record in records:
        kind, _space, rest = record.partition(" ")
        if kind == "#":
            read_status_header(status, rest.split(" "))
        elif kind == "?":
            status.untracked.append(rest)
        elif kind == "!":
            status.ignored.append(rest)
        elif kind in STATUS_FIELDS:
            path = record.split(" ", STATUS_FIELDS[kind])[-1]
            status.changed.append(path)
            if rest[0] != ".":
                status.staged.append(path)
            if kind == RENAMED_KIND:
                next(records, None)
    return status


def read_status(folder: str, *options: str) -> Status:
    """Read the status of a working tree, raising GitError when git cannot tell it."""
    return parse_status(call_git(folder, ["status", "--porcelain=v2", "--branch", "--ahead-behind", "-z", *options]))


# CORE - REPO FILES ---------------------------------------------------------------- #


def read_push_commits(state: RepoState) -> List[str]:
    """Give the commits that a push of the current branch would send, newest first, each as its short name and its subject. Without a remote branch, they are those that no remote has, and without a remote there are none."""
    has_upstream = state.upstream and git_or_none(state.top, "rev-parse", "--verify", "--quiet", "@{upstream}^{commit}") is not None
    if not has_upstream and not git_lines(state.top, "remote"):
        return []
    span = ["@{upstream}..HEAD"] if has_upstream else ["HEAD", "--not", "--remotes"]
    return git_lines(state.top, "log", "--no-color", "--no-show-signature", "--format=%h %s", *span, "--")


def read_files(state: RepoState) -> None:
    """Fill in the branch of a repo, what a push would send, and its changed and untracked files, or the problem that kept git from telling them."""
    try:
        status = read_status(state.top, "--untracked-files=all")
    except GitError as error:
        state.problem = str(error)
        return
    state.branch, state.upstream, state.ahead, state.behind = status.branch, status.upstream, status.ahead, status.behind
    state.changed = [f"{state.top}/{path}" for path in status.changed]
    state.staged = [f"{state.top}/{path}" for path in status.staged]
    state.untracked = [f"{state.top}/{path}" for path in status.untracked if not path.endswith("/")]
    state.nested_repos = [f"{state.top}/{path}".rstrip("/") for path in status.untracked if path.endswith("/")]
    state.push_commits = read_push_commits(state) if state.branch else []
