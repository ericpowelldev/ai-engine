# engine-session

The life of one session: its values, the orientation report at its start, its wrap, and the cold wrap of an idle one.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `cold_wrap.give_up_seconds` | `21600` |
| `cold_wrap.idle_seconds` | `3300` |
| `orientation.part_chars` | `2400` |
| `orientation.shown_parts` | `[]` |
| `features.values` | `true` |
| `features.orientation` | `true` |
| `features.wrap` | `true` |
| `features.cold_wrap` | `true` |

<!-- /generated -->

- `cold_wrap.give_up_seconds`: how long one watcher of the cold wrap lasts.
- `cold_wrap.idle_seconds`: how long a session sits idle before the cold wrap wakes it.
- `orientation.part_chars`: the size limit of a part of the report in characters; a part over it is cut and ends with a notice, the part `issues` is cut by whole issues and names the wiring's log, and zero cuts nothing.
- `orientation.shown_parts`: the names of the report's parts that show; an empty list shows every part.

## Features

| Feature | What it does |
|---|---|
| `values` | Named texts of a session, kept while it runs by the script `set`, repeated by the orientation report, and the identifier that every later command of the session has |
| `orientation` | The orientation report, printed at every start of a session and by the skill `orient` |
| `wrap` | The skill `wrap`, which brings the records up to date and cleans up, and the text on where temporary files go |
| `cold_wrap` | The skill `cold-wrap`, and the watcher that wakes an idle session to run it |

`docs/` holds one document per concept.
