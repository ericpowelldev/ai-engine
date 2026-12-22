---
description: Wrap up the session: bring the records up to date so the next session continues where this one stopped, clean up what the session made, and report.
triggered_by: architect
feature: wrap
---

# Wrap

Bring the records up to date, clean up, and report. Do not stop to ask the architect anything: write what is confirmed, and put the rest in the report.

## Collect

1. Gather what the session decided, found, and left open, and what it made.
2. Run `{{SCRIPT:wrap_state}}`. It prints when the session began, the values the session kept, and the files that changed in the working folder after the session began. Add each folder the session worked in with `--folder <folder>`, and run it again. When it finds no session, it lists the files changed in the last hours, which `--hours <hours>` sets.
3. Match each item of step 1 and each changed file against the records of the place the session worked in.

## Records

<!-- amendable: Records -->
1. Write each item that is missing from the records to the place that the project's own content names for it. Record only what the architect confirmed in this session. Put every other item in the report.
2. Rewrite each living document that the session made stale, so it states what is true now.
3. Remove the files that the session left in the folder for temporary files, and any it made elsewhere, and stop what it started.
<!-- /amendable -->

## Report

<!-- amendable: Report -->
- **Done:** what the session finished.
- **Open:** what is left, and what the next session needs to know first.
- **Recorded:** each record written or rewritten, with its place.
- **Unrecorded:** each item that was not confirmed, for the architect to decide.
- **Cleaned:** each temporary file removed and each program stopped.
<!-- /amendable -->
