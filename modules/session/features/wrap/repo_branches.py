"""The local branches of a repo: the base branch, which of them are finished, and when each was last used."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Set, Tuple

from .repo_git import HEADS, REMOTES, count_lone_commits, git_lines, git_or_none
from .repo_states import BranchState, Question, RepoState, WorktreeState
from .repo_use import is_made_by_session, log_entries, newest, switch_times, time_of
from .repo_worktrees import record_folders

# CONSTANTS ---------------------------------------------------------------- #

FIRST_REMOTE = "origin"
BASE_NAMES = ("main", "master")

# CORE - BRANCHES ---------------------------------------------------------------- #


def find_base(folder: str, references: Set[str]) -> str:
    """Give the reference of the base branch: the default branch of the first remote, or of the only one, else `main` or `master`, or an empty text when there is none."""
    remotes = git_lines(folder, "remote")
    remote = FIRST_REMOTE if FIRST_REMOTE in remotes else remotes[0] if len(remotes) == 1 else ""
    default = (git_or_none(folder, "symbolic-ref", "--quiet", f"{REMOTES}{remote}/HEAD") or "").strip() if remote else ""
    if default in references:
        return default
    return next((HEADS + name for name in BASE_NAMES if HEADS + name in references), "")


def short_name(reference: str) -> str:
    """Give the name of a branch without the folder that its reference is in."""
    return re.sub(f"^(?:{HEADS}|{REMOTES})", "", reference)


def list_branches(folder: str) -> Tuple[List[BranchState], str]:
    """List the local branches of a repo, with whether each is merged into the base branch and whether its remote branch is gone, and give the base branch's reference. A branch that is another name for a branch is left out."""
    rows = [line.split("\0") for line in git_lines(folder, "for-each-ref", "--format=%(refname)%00%(objectname)%00%(upstream)%00%(symref)", HEADS, REMOTES)]
    references = {name for name, *_rest in rows}
    base = find_base(folder, references)
    merged = set(git_lines(folder, "for-each-ref", f"--merged={base}", "--format=%(refname)", HEADS)) if base else set()
    branches = [
        BranchState(name[len(HEADS) :], commit, short_name(upstream), name in merged, upstream.startswith(REMOTES) and upstream not in references)
        for name, commit, upstream, symbolic in rows
        if name.startswith(HEADS) and not symbolic
    ]
    return branches, base


def switches_of(common: Path) -> Dict[str, float]:
    """Give, for each branch that a worktree of a repo was switched to or from, the time of the last switch."""
    times: Dict[str, float] = {}
    for record in (common, *(record for _path, record in record_folders(common))):
        for name, moment in switch_times(log_entries(record / "logs" / "HEAD")).items():
            times[name] = max(times.get(name, 0.0), moment)
    return times


def judge_branch_use(branch: BranchState, common: Path, switched: Optional[float], question: Question) -> None:
    """Tell when a branch was last used, by its log, its reference, and the switches to and from it, and whether the session made it. Without any of them, it was last used no later than the packed references were written."""
    entries = log_entries(common / "logs" / HEADS / branch.name)
    logged = entries[-1][1] if entries else None
    branch.last_used = newest(logged, time_of(common / HEADS / branch.name), switched)
    if branch.last_used is None:
        branch.last_used = time_of(common / "packed-refs")
    made = entries[0][1] if entries and not entries[0][0].strip("0") else None
    branch.is_own = question.traces.is_in_name(branch.name) or is_made_by_session(question.traces, branch.name, made)
    branch.is_in_use = not branch.is_own and (branch.last_used is None or branch.last_used >= question.in_use_since)


def read_branches(state: RepoState, held: Mapping[str, List[WorktreeState]], question: Question) -> None:
    """Fill in the branches of a repo. The commits of a branch whose remote branch is gone count as found elsewhere only when a branch that is not finished, a remote, or a tag has them, since finished branches can go together."""
    common = Path(state.common_folder)
    state.branches, base = list_branches(state.common_folder)
    state.base = short_name(base)
    switched = switches_of(common)
    finished = [branch.name for branch in state.branches if branch.is_merged or branch.is_gone]
    for branch in state.branches:
        branch.worktrees = [worktree.path for worktree in held.get(branch.name, [])]
        judge_branch_use(branch, common, switched.get(branch.name), question)
        if branch.is_gone and not branch.is_merged:
            branch.lone_commits = count_lone_commits(state.common_folder, branch.commit, finished)
