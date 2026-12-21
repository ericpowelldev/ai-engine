# content-outside-changes: the wiring for Claude

Claude Code writes some files by itself inside the skills folder of a wired folder, so a change there is no change of the wiring's to report. This folder claims those places for Claude.

## What it hands

In the hand phase, `claimed_places.py` hands one claim in the form `outside_changes_claim` for each pattern of `CLAIMED_PATTERNS` in that file, built with `build_pattern_claim`. The patterns cover two places under the skills folder:

- the folder where Claude Code keeps the skills it removed;
- the folder where Claude Code records the skills synced from the account.

A file added, changed, or removed in one of these places is never reported as an outside change, whatever the module's options say.

## Claude Code features used

- Skills in the configuration folder that the launcher gives Claude Code, which the wired folder is.
- Claude Code's own bookkeeping of removed skills and of skills synced from the account, inside the skills folder.
