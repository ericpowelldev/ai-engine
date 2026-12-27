"""The state of the git repos that a session touched, for the wrap: their branch, what a push would send, their changed and untracked files, and the branches and worktrees that are no longer needed.

`read_repos` finds the repos of some paths and reads each one. A git call has a time limit, takes no optional lock, and asks for nothing. Only the fetch, which the caller gives, touches the network or changes a repo, and `fetch_and_prune` is the one for real use.
A branch is finished when it is merged into the base branch or when its remote branch is gone. The base branch is the remote's default branch, else `main` or `master`, and with none of them no branch is merged.
A finished branch or a worktree is offered only when nothing speaks against it: it is not in use, its commits could be counted, and no worktree that stays has it checked out. What cannot be told counts against it. An offer whose mistake would lose something needs a yes of its own. This file removes nothing.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional

from lib.names.system_paths import native_path

from .leftovers import GIT_ENTRY_NAME, SessionTraces, is_repo, path_key
from .repo_branches import read_branches
from .repo_files import read_files
from .repo_git import REMOTES, GitError, call_git, git_lines, git_or_none
from .repo_offers import settle_offers
from .repo_states import Question, RepoState
from .repo_worktrees import read_worktrees

# TYPES ---------------------------------------------------------------- #

# Fetches a repo, and gives one line on why it could not, or an empty text.
Fetch = Callable[[str], str]

# CONSTANTS ---------------------------------------------------------------- #

FETCH_SECONDS = 20
# The settings that keep a fetch from starting the upkeep that removes objects.
FETCH_WORDS = ("-c", "gc.auto=0", "-c", "maintenance.auto=false", "fetch", "--quiet", "--prune", "--no-prune-tags", "--no-recurse-submodules")
SSH_VARIABLES = ("GIT_SSH", "GIT_SSH_COMMAND")
SSH_WITHOUT_PROMPT = "ssh -o BatchMode=yes"

# CORE - FINDING REPOS ---------------------------------------------------------------- #


def folder_with_repo(path: str) -> Optional[str]:
    """Give the nearest folder at or above a path that looks like the top of a repo, or None. The path itself need not exist any more."""
    start = Path(native_path(path))
    for folder in (start, *start.parents):
        try:
            if folder.name != GIT_ENTRY_NAME and folder.is_dir() and is_repo(os.listdir(folder)):
                return str(folder)
        except OSError:
            continue
    return None


def open_repo(folder: str) -> RepoState:
    """Give the repo that a folder is the top of, with its shared folder, and as its problem why git cannot read it."""
    state = RepoState(Path(folder).as_posix())
    try:
        inside = call_git(folder, ["rev-parse", "--is-inside-work-tree"]).strip()
        state.is_bare = inside != "true"
        state.top = call_git(folder, ["rev-parse", "--absolute-git-dir" if state.is_bare else "--show-toplevel"]).strip()
        shared = call_git(state.top, ["rev-parse", "--git-common-dir"]).strip()
    except GitError as error:
        state.problem = str(error)
        return state
    state.common_folder = os.path.realpath(os.path.join(state.top, shared))
    return state


def find_repos(paths: Iterable[str]) -> List[RepoState]:
    """Give each repo that some files and folders are in, once. A path that is in no repo gives none."""
    folders = dict.fromkeys(filter(None, map(folder_with_repo, dict.fromkeys(paths))))
    repos: Dict[str, RepoState] = {}
    for folder in folders:
        state = open_repo(folder)
        repos.setdefault(path_key(state.top), state)
    return list(repos.values())


# CORE - FETCH ---------------------------------------------------------------- #


def writes_only_remote_branches(folder: str) -> bool:
    """Tell whether every fetch of a repo writes only into the branches of its remotes. A pruning fetch that writes elsewhere would delete local branches or tags."""
    specs = [line.split(" ", 1)[-1] for line in git_lines(folder, "config", "--get-regexp", r"^remote\..*\.fetch$")]
    targets = [spec.split(":", 1)[1] for spec in specs if ":" in spec]
    return all(target.startswith(REMOTES) for target in targets)


def fetch_and_prune(folder: str) -> str:
    """Fetch a repo and drop its remote branches that are gone, asking for nothing, and give one line on why it could not, or an empty text."""
    if not git_lines(folder, "remote"):
        return ""
    if not writes_only_remote_branches(folder):
        return "not fetched, since a fetch of this repo writes into its own branches or tags"
    is_ssh_set = any(os.environ.get(name) for name in SSH_VARIABLES) or git_or_none(folder, "config", "core.sshCommand")
    try:
        call_git(folder, FETCH_WORDS, FETCH_SECONDS, "fetch", {} if is_ssh_set else {"GIT_SSH_COMMAND": SSH_WITHOUT_PROMPT})
    except GitError as error:
        return str(error)
    return ""


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def read_repo(state: RepoState, question: Question, fetch: Optional[Fetch]) -> None:
    """Fill in the state of one repo: fetch it, then read its files, its worktrees, and its branches."""
    if fetch:
        state.fetch_problem = fetch(state.top)
    if not state.is_bare:
        read_files(state, question.traces.started)
    if state.problem:
        return
    try:
        held = read_worktrees(state, question)
    except GitError as error:
        state.problem = str(error)
        return
    read_branches(state, held, question)
    settle_offers(state, held, question)


def read_repos(paths: Iterable[str], traces: SessionTraces, in_use_since: float, working_folders: Iterable[str], fetch: Optional[Fetch] = None) -> List[RepoState]:
    """Read the state of each repo that some files and folders are in. No worktree that the session works in is offered. Worktrees of one repo share their branches and worktrees, so only the first has them, and the others name it."""
    question = Question(traces, in_use_since, tuple(map(path_key, working_folders)))
    first: Dict[str, str] = {}
    repos = find_repos(paths)
    for state in repos:
        if state.problem:
            continue
        state.shared_with = first.get(state.common_folder, "")
        if state.shared_with:
            read_files(state, traces.started)
            continue
        read_repo(state, question, fetch)
        if not state.problem:
            first[state.common_folder] = state.top
    return repos
