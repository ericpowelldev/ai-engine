---
description: Write to the log of an atlas. Use to record a decision or a finding in an atlas.
feature: atlas
---

# Atlas log

## The atlas

{{INCLUDE:docs/working-in-an-atlas.md#The atlas}}

## Writing to the log

The log is append-only. Write to it with `{{SCRIPT:atlas}} log "<text>"`, which adds one entry with the date and time. Never edit or delete an entry.

Write an entry for each of these:

- A decision, with what was decided and why.
- A finding that changes the work.

Where the work stands and what comes next goes in the handoff, which the skill `wrap` writes.

An entry is a few plain sentences that a reader with no other context can follow. A line break inside the text continues the entry.
