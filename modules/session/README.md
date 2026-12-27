# engine-session

The life of one session: its values, the orientation report at its start, its compaction, its wrap, its idle wrap, and the cleanup of old session folders.

## Features

| Feature | What it does |
|---|---|
| `values` | Named texts of a session, kept while it runs by the script `set`, repeated by the orientation report, and the identifier that every later command of the session has |
| `cleanup` | The removal, at a session's start, of the session folders left unused |
| `orientation` | The orientation report, printed at every start of a session, and the skill `orient`, a quick study of the project that starts from it |
| `compaction` | What the summary of a compaction is asked to keep: the open decisions and where the work stands |
| `wrap` | The skill `wrap`, which brings the records up to date and cleans up, and the text on where temporary files go, for a session and for its workers |
| `idle_wrap` | The skill `idle-wrap`, and the watcher that wakes an idle session to run it |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `cleanup.unused_days` | `90` |
| `idle_wrap.give_up_seconds` | `21600` |
| `idle_wrap.idle_seconds` | `3300` |
| `orientation.shown_parts` | `[]` |
| `wrap.in_use_hours` | `24` |
| `wrap.leftover_patterns` | `[]` |
| `features.values` | `true` |
| `features.cleanup` | `true` |
| `features.orientation` | `true` |
| `features.compaction` | `true` |
| `features.wrap` | `true` |
| `features.idle_wrap` | `true` |

<!-- /generated -->

- `cleanup.unused_days`: how many days a session folder stays unused before it is removed, a whole number above zero (`docs/cleanup.md`).
- `idle_wrap.give_up_seconds`: how long one watcher of the idle wrap lasts.
- `idle_wrap.idle_seconds`: how long a session sits idle before the idle wrap wakes it.
- `orientation.shown_parts`: the names of the report's parts that show; an empty list shows every part.
- `wrap.in_use_hours`: within how many hours a change marks a thing that is not the session's own as in use, a number above zero.
- `wrap.leftover_patterns`: shell patterns of the names, in the system's temporary folder, of files that the wrap counts as leftovers.

The module's limits are the groups `session_report`, for a part of the report and, by `session_report.total`, for the whole of it (`docs/report.md`), and `script_output`, for what the skill `wrap` is shown, of the profile's section `limits` (the engine's `docs/load-order-and-settings.md`, section *Limits*).

`docs/` holds one document per concept.
