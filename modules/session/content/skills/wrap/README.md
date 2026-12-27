---
description: Wrap up the session: bring the records up to date so the next session continues where this one stopped, report the state of each repo, and offer to clean up, commit, and push.
triggered_by: architect
feature: wrap
---

# Wrap

Bring the records up to date, then report, and end with one offer: what to clean up, and what to commit and push. Do not stop to ask the architect anything before the report, and remove, commit, and push nothing before the architect answers the offer.

## Collect

<!-- amendable: Collect -->
1. Gather what the session decided, found, and left open, and what it made: files, programs that still run, branches, and worktrees.
2. Run `{{SCRIPT:wrap_state}} --fetch`. It prints when the session began, the values it kept, the state of each repo it touched, the files that the agent wrote, the other files that changed, and what is left over. Add `--folder <folder>` for each folder that the session changed only through commands, which the script cannot see. When it finds no session, it lists the files changed in the last hours, which `--hours <hours>` sets.
3. Match each item of step 1 and each file that the agent wrote against the records of the place the session worked in.
<!-- /amendable -->

## Records

<!-- amendable: Records -->
1. Write each item that is missing from the records to the place that the project's own content names for it. Record only what the architect confirmed in this session.
2. Run `{{SCRIPT:notes}} show`. When it prints open notes, close them with `{{SCRIPT:notes}} close --session <id>`, with the identifier that they name, and take each item in them that is still open into the next step.
3. Save every item that is not confirmed, each on a line that starts with "Unconfirmed:", with `{{SCRIPT:notes}} append "<text>"`, so that the next session in this folder shows it. Put it in the report too.
4. Rewrite each living document that the session made stale, so it states what is true now.
<!-- /amendable -->

## Report

<!-- amendable: Report -->
- **Done:** what the session finished.
- **Open:** what is left, and what the next session needs to know first.
- **Recorded:** each record written or rewritten, with its place.
- **Unrecorded:** each item that was not confirmed, for the architect to decide.
- **Repos:** for each repo, its branch, what is not committed, and what is not pushed.
<!-- /amendable -->

## The offer

End the reply with the offer, after everything else. Leave out a part that has nothing in it.

1. **Clean up:** a numbered list of what you will remove or stop, each with its reason in a few words. Judge each leftover that the script prints before it goes on the list, and open each document that another session made: a plan or notes go under part 2, or stay when open work needs them.
   - The session's own temporary files, and the programs that it started.
   - Unused junk of other sessions that the script lists. An untracked file in a repo is on the list only when it is plainly junk, such as a log or a dump, and never when it can be work.
   - Local branches that are merged or whose remote branch is gone, their clean worktrees, and the records of worktrees whose folder is gone.
2. **Needs its own yes:** what the script marks so, each with the reason it prints and what a mistake would lose. A file to commit that something else changed later, and a commit to push that this session did not make, belong here too.
3. **Commit:** for each repo, the files of this session that the commit would hold, and its message. Name the files that others changed apart, as left out.
4. **Push:** for each repo, the branch and the commits that would go.
5. **The question:** ask for one yes to the parts 1, 3, and 4, and for a yes to each item of part 2 by its number.

Never offer what the script shows as in use, the current branch, the base branch, or a file that open work still needs, such as a plan that is not built yet. Name such a file under *Open*.

## After the answer

Do only what the architect said yes to, in this order: commit, push, then clean up, so that nothing is removed before it is safe.

- **Before the first of them, and again before the first removal,** run `{{SCRIPT:wrap_state}}` with the same `--folder` values. Leave each item that it no longer offers, or shows with another reason or mark, and say so.
- **A commit** has only the files that the offer named: name each path in the commit command itself, since others can have staged files too.
- **A worktree** goes before its branch, with the git command that removes a worktree, also when its folder is missing. Never force it: when git refuses, leave it and say why.
- **A branch** goes with the git delete that refuses an unmerged branch. Git can refuse one that is merged elsewhere: force the delete only when the second run still offers the branch with no commits found nowhere else, or when the architect gave it a yes of its own.
- **A program** is stopped only when this session started it.

Then say in a few lines what was done and what was left.
