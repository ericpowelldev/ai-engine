---
name: atlas-log
description: Write to the log of an atlas. Use to record a decision, a finding, or where a session stopped in an atlas.
---

# Atlas log

## The atlas

{{INCLUDE:docs/working-in-an-atlas.md#The atlas}}

## Writing to the log

The log is append-only. Write to it with `{{SCRIPT:atlas}} log "<text>"`, which adds one entry with the date and time. Never edit or delete an entry.

Write an entry for each of these:

- A decision, with what was decided and why.
- A finding that changes the work.
- Where a session stopped, and what comes next.

An entry is a few plain sentences that a reader with no other context can follow. A line break inside the text continues the entry.
