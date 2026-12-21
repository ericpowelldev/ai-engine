# Flags

A flag names the entry by its content-type, its kind, and its name. A field that the metadata lacks is never flagged.

- **Impact:** `impact` is a score of how much the entry matters. An entry whose numeric `impact` is below `admit_from_impact` is a candidate for removal. A value that is no number is ignored.
- **Probation:** `date` is the day the entry was added, as year-month-day. From the day its probation of `probation_days` ends, the entry is flagged until it is confirmed: `confirmed`, as year-month-day, is the day it was confirmed. A `date` that is not written so is flagged, and that entry's probation is not checked.

A handed value that is not in the form of an entry's metadata is a wiring issue, and is skipped. An option of the wrong form takes its default, with a wiring issue.
