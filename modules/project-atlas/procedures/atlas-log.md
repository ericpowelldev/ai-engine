---
name: atlas-log
description: Write to the log of an atlas. Use to record a decision, a finding, or where a session stopped in an atlas.
started_by: both
---

# Atlas log

## The atlas

An atlas is the place where the records of a project are tracked. A folder is an atlas when its profile, in `.profile/`, names a project in the settings of the atlas module. Its map of records says where each type of record is stored, and the atlas script keeps its tasks and its log.

Three procedures cover the work in an atlas:

- {{PROCEDURE:atlas-tasks}}: tasks, epics, cards, and statuses.
- {{PROCEDURE:atlas-log}}: the log.
- {{PROCEDURE:atlas-map}}: the map of records, and records stored outside the atlas.

Every action starts the same way: `{{SCRIPT:atlas}} <action> ...`. The script finds the atlas from the working folder upward, or from `--atlas <folder>`, and reads the atlas's settings from the session's profile with the atlas's profile laid over it. It exits 2 with a reason when it refuses a request, and 3 when a record stored outside has no tooling or its tooling lacks the action: report either plainly to the architect, and never do by hand what the script refused.

To read where the work stands, run `show`. It prints the project, the number of tasks in each status, and the tasks that are next.

## Writing to the log

The log is append-only. Write to it with `{{SCRIPT:atlas}} log "<text>"`, which adds one entry with the date and time. Never edit or delete an entry.

Write an entry for each of these:

- A decision, with what was decided and why.
- A finding that changes the work.
- Where a session stopped, and what comes next.

An entry is a few plain sentences that a reader with no other context can follow. A line break inside the text continues the entry.
