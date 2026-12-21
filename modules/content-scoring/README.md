# content-scoring

Flagging entries by their scores. In the last phase of a wiring, the metadata of every entry that a content-type module hands is read, and each flag is reported as a wiring issue.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `probation_days` | `90` |
| `admit_from_impact` | `3` |

<!-- /generated -->

- `probation_days`: the days from an entry's `date` until its probation ends, a whole number from zero.
- `admit_from_impact`: the score an entry's `impact` must reach, a number from zero.

`docs/` holds one document per concept.
