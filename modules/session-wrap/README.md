# session-wrap

Wrapping a session: the procedure `wrap`, which brings the records of a session up to date so the next session goes on where this one stopped, cleans up what the session made, and reports; the always-on text on where files go, which names the folder for temporary files; and the cold wrap, a watcher that wakes an idle session which changed files since its last wrap, so that the agent captures what a compaction would lose.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `give_up_seconds` | `21600` |
| `idle_seconds` | `3300` |

<!-- /generated -->

- `idle_seconds`: the seconds that a session is idle before it is woken.
- `give_up_seconds`: the seconds that a watcher lives.

`docs/` holds one document per concept.
