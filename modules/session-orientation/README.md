# session-orientation

The orientation report: a fixed, short report printed at every start of a session (a launch, a resume, a clear, a compaction) and on demand by the procedure `orient`. Its header names the working folder, and it holds the issues of the last wiring and the part that each loaded module hands for it.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `part_chars` | `2400` |
| `shown_parts` | `[]` |

<!-- /generated -->

- `part_chars`: the size limit of a part in characters; a part over it is cut and ends with a notice, the part `issues` is cut by whole issues and names the wiring's log, and zero cuts nothing.
- `shown_parts`: the names of the parts that show, in the order of the parts; an empty list shows every part.

`docs/` holds one document per concept.
