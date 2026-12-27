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
2. Save every other item, each on a line that starts with "Unconfirmed:", with `{{SCRIPT:notes}} append "<text>"`, so that the next session in this folder shows it. Put it in the report too.
3. Rewrite each living document that the session made stale, so it states what is true now.
4. When the notes of an earlier session were shown and the architect has settled all of them, run `{{SCRIPT:notes}} close --session <id>` with the identifier that the notes name.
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

1. **Clean up:** a numbered list of what you will remove or stop, each with its reason in a few words. Judge each leftover that the script prints before it goes on the list.
   - The session's own temporary files, and the programs that it started.
   - Unused junk of other sessions that the script lists. An untracked file in a repo is on the list only when it is plainly junk, such as a log or a dump, and never when it can be work.
   - Local branches that are merged or whose remote branch is gone, and their clean worktrees.
2. **Needs its own yes:** what a mistake would lose, each with what would be lost: a branch with commits found nowhere else, a worktree with ignored files, and a file that the session is known to have made only by a command.
3. **Commit:** for each repo, the files of this session that the commit would hold, and its message. Name the files that others changed apart, as left out.
4. **Push:** for each repo, the branch and the commits that would go.
5. **The question:** ask for one yes to the parts 1, 3, and 4, and for a yes to each item of part 2 by its number.

Never offer what the script shows as in use, the current branch, the base branch, or a file that open work still needs, such as a plan that is not built yet. Name such a file under *Open*.

## After the answer

Do only what the architect said yes to, in this order: commit, push, then clean up, so that nothing is removed before it is safe.

- **Before each removal,** check again that the item is as the report showed it. When it changed, leave it and say so.
- **A commit** has only the files that the offer named.
- **A branch** is removed with the git command that refuses an unmerged one, and a worktree with the one that refuses changes. Force neither without a yes of its own.
- **A program** is stopped only when this session started it.

Then say in a few lines what was done and what was left.
