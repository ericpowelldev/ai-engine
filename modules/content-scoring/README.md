# content-scoring

Flags entries by their scores. In the last phase of a wiring, the module reads the metadata of every entry that a content-type module hands, and reports each flag as a wiring issue.

- `module.json` declares the module and its options.
- `wiring/shared/` holds the connector of the last phase and the flags.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

The defaults are in `module.json`.

| Option | What it does |
|---|---|
| `probation_days` | The days from an entry's `date` until its probation ends, a whole number from zero |
| `admit_from_impact` | The score an entry's `impact` must reach, a number from zero |

Options that cannot be used are a wiring issue each, and then no entry is scored.

## Forms handed and read

### Flags

A flag names the entry by its content-type, its kind, and its name. A field that the metadata lacks is never flagged.

- **Impact:** `impact` is a score of how much the entry matters. An entry whose numeric `impact` is below `admit_from_impact` is a candidate for removal. A value that is no number is ignored.
- **Probation:** `date` is the day the entry was added, as year-month-day. From the day its probation of `probation_days` ends, the entry is flagged until it is confirmed: `confirmed`, as year-month-day, is the day it was confirmed. A `date` that is not written so is flagged, and that entry's probation is not checked.

A handed value that is not in the form of an entry's metadata is a wiring issue, and is skipped.
