"""The local branches of a repo: the base branch, which of them are finished, and when each was last used."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Mapping, Sequence, Set, Tuple

from .leftovers import name_form
from .repo_git import HEADS, REMOTES, count_lone_commits, git_lines, git_or_none, short_name
from .repo_states import BranchState, Question, RepoState, WorktreeState
from .repo_use import Use, file_uses, is_known_use, log_entries, log_uses, names_made_at, newest, switches, time_of
from .repo_worktrees import record_folders

# CONSTANTS ---------------------------------------------------------------- #

FIRST_REMOTE = "origin"
BASE_NAMES = ("main", "master")

# CORE - BRANCHES ---------------------------------------------------------------- #


def find_base(folder: str, remotes: Sequence[str], references: Set[str]) -> str:
    """Give the reference of the base branch: the default branch of the first remote, or of the only one, else `main` or `master`, or an empty text when there is none."""
    remote = FIRST_REMOTE if FIRST_REMOTE in remotes else remotes[0] if len(remotes) == 1 else ""
    default = (git_or_none(folder, "symbolic-ref", "--quiet", f"{REMOTES}{remote}/HEAD") or "").strip() if remote else ""
    if default in references:
        return default
    return next((HEADS + name for name in BASE_NAMES if HEADS + name in references), "")


def find_remote_branch(name: str, upstream: str, base: str, remotes: Sequence[str], references: Set[str]) -> str:
    """Give the reference of the branch that a remote still has of a local one, or an empty text: its upstream, unless that is the base branch, else a remote branch of the same name."""
    if upstream.startswith(REMOTES) and upstream in references and upstream != base:
        return upstream
    return next((REMOTES + f"{remote}/{name}" for remote in remotes if REMOTES + f"{remote}/{name}" in references), "")


def list_branches(folder: str) -> Tuple[List[BranchState], str]:
    """List the local branches of a repo, with whether each is merged into the base branch, whether its remote branch is gone, and the one that a remote still has, and give the base branch's reference. A branch that is another name for a branch is left out."""
    rows = [line.split("\0") for line in git_lines(folder, "for-each-ref", "--format=%(refname)%00%(objectname)%00%(upstream)%00%(symref)", HEADS, REMOTES)]
    references = {name for name, *_rest in rows}
    remotes = git_lines(folder, "remote")
    base = find_base(folder, remotes, references)
    merged = set(git_lines(folder, "for-each-ref", f"--merged={base}", "--format=%(refname)", HEADS)) if base else set()
    branches = [
        BranchState(
            name[len(HEADS) :],
            commit,
            short_name(upstream),
            name in merged,
            upstream.startswith(REMOTES) and upstream not in references,
            short_name(find_remote_branch(name[len(HEADS) :], upstream, base, remotes, references)),
        )
        for name, commit, upstream, symbolic in rows
        if name.startswith(HEADS) and not symbolic
    ]
    return branches, base


def switches_of(common: Path) -> Dict[str, List[Use]]:
    """Give, for each branch, the switches to or from it in any worktree of a repo."""
    found: Dict[str, List[Use]] = {}
    for record in (common, *(record for _path, record in record_folders(common))):
        for name, uses in switches(log_entries(record / "logs" / "HEAD")).items():
            found.setdefault(name, []).extend(uses)
    return found


def judge_branch_use(branch: BranchState, common: Path, switched: Sequence[Use], folders: Sequence[str], question: Question) -> None:
    """Tell when a branch was last used, by its log, its reference, and the switches to and from it, whether the session made it, and whether an own one has a use within the in-use time that the session does not account for. Without any of them, it was last used no later than the packed references were written."""
    traces, since = question.traces, question.in_use_since
    entries = log_entries(common / "logs" / HEADS / branch.name)
    logged = log_uses(entries, [branch.name], folders)
    written = time_of(common / HEADS / branch.name)
    if not entries and not switched and written is None:
        written = time_of(common / "packed-refs")
    uses = [*logged, *switched, *file_uses(written, logged, [branch.name, *folders])]
    branch.last_used = newest(written, *(use.moment for use in uses))
    made = entries[0][1] if entries and not entries[0][0].strip("0") else None
    branch.is_own = traces.is_in_name(branch.name) or name_form(branch.name) in names_made_at(traces, made).branches
    is_recent = branch.last_used is None or branch.last_used >= since
    branch.is_in_use = is_recent and not branch.is_own
    branch.has_unknown_use = is_recent and branch.is_own and (not uses or any(use.moment >= since and not is_known_use(traces, use) for use in uses))


def read_branches(state: RepoState, held: Mapping[str, List[WorktreeState]], question: Question) -> None:
    """Fill in the branches of a repo. The commits of a branch whose remote branch is gone count as found elsewhere only when a branch that is not finished, a remote, or a tag has them, since finished branches can go together. They are not counted for a branch in use, which stays."""
    common = Path(state.common_folder)
    state.branches, base = list_branches(state.common_folder)
    state.base = short_name(base)
    switched = switches_of(common)
    finished = [branch.name for branch in state.branches if branch.is_merged or branch.is_gone]
    for branch in state.branches:
        holders = held.get(branch.name, [])
        branch.worktrees = [worktree.path for worktree in holders]
        folders = [Path(worktree.path).name for worktree in holders if not worktree.is_main]
        judge_branch_use(branch, common, switched.get(branch.name, ()), folders, question)
        if branch.is_gone and not branch.is_merged and not branch.is_in_use:
            branch.lone_commits = count_lone_commits(state.common_folder, branch.commit, finished)
