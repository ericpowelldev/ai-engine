"""The state of one working tree of a repo: its branch, what a push would send, and its changed, untracked, and ignored files."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Tuple

from .repo_git import HEADS, REMOTES, GitError, call_git, git_lines, git_or_none, short_name
from .repo_states import CommitState, RepoState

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

COMMIT_FIELDS = "%h%x00%an%x00%ae%x00%at%x00%s"
PUSH_FIELDS = "%(upstream)%00%(upstream:remoteref)%00%(push)"
# The mail address in an author as git writes it.
AUTHOR_MAIL = re.compile(r"<(.*)>")
# The commits that no remote has, and those that no branch, no remote, and no tag has.
IN_NO_REMOTE = ("HEAD", "--not", "--remotes")
IN_NOTHING_ELSE = ("HEAD", "--not", "--branches", "--remotes", "--tags")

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


# CORE - COMMITS ---------------------------------------------------------------- #


def read_commits(folder: str, started: float, *span: str) -> List[CommitState]:
    """Give some commits of a repo, newest first. Without an author that git takes for the repo, every commit is by another one."""
    author = AUTHOR_MAIL.search(git_or_none(folder, "var", "GIT_AUTHOR_IDENT") or "")
    own_mail = author.group(1).lower() if author else None
    commits = []
    for line in git_lines(folder, "log", "--no-color", "--no-show-signature", f"--format={COMMIT_FIELDS}", *span, "--"):
        commit, name, mail, made, subject = line.split("\0")
        commits.append(CommitState(commit, subject, name or mail, float(made), float(made) < int(started), mail.lower() != own_mail))
    return commits


def is_commit(folder: str, reference: str) -> bool:
    """Tell whether a reference is there and leads to a commit."""
    return bool(reference) and git_or_none(folder, "rev-parse", "--verify", "--quiet", f"{reference}^{{commit}}") is not None


def plan_push(state: RepoState) -> Tuple[Tuple[str, ...], str]:
    """Give the span of the commits that a push of the current branch would send, empty when none can be told, and a note on where it goes when that is not the remote branch of the same name. Without a remote branch, they are the commits that no remote has."""
    own = HEADS + state.branch
    (upstream, remote_name, target), *_rest = [line.split("\0") for line in git_lines(state.top, "for-each-ref", f"--format={PUSH_FIELDS}", own)] or [("", "", "")]
    name = short_name(upstream)
    goal = target if is_commit(state.top, target) else ""
    if not upstream.startswith(REMOTES):
        return (f"{goal}..HEAD",) if goal else IN_NO_REMOTE, f"its upstream {name} is a local branch, so a push has to name where it goes" if upstream else ""
    if not is_commit(state.top, upstream):
        return (), f"no commits are listed, since its remote branch {name} is gone, and a push would make it again"
    if target and target != upstream:
        return (f"{goal}..HEAD",) if goal else IN_NO_REMOTE, f"it would go to {short_name(target)}, not to its upstream {name}"
    note = ""
    if remote_name != own:
        goes = f"it would go to {name}" if target else "git refuses it until it names where it goes"
        note = f"{goes}, since its upstream {name} has another name than the branch"
    return (f"{upstream}..HEAD",), note


# CORE - REPO FILES ---------------------------------------------------------------- #


def read_push(state: RepoState, started: float) -> None:
    """Fill in the commits that a push of the current branch would send, and the note on where they would go. Without a remote there are none."""
    if git_lines(state.top, "remote"):
        span, state.push_note = plan_push(state)
        state.push_commits = read_commits(state.top, started, *span) if span else []


def read_files(state: RepoState, started: float) -> None:
    """Fill in the branch of a repo, what a push would send, or what only its HEAD has when it is on no branch, and its changed and untracked files, or the problem that kept git from telling them."""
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
    if state.branch:
        read_push(state, started)
    else:
        state.lone_commits = read_commits(state.top, started, *IN_NOTHING_ELSE)
