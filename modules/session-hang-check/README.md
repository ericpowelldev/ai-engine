# session-hang-check

A watcher that wakes a session when one of its workers or one of its background commands has hung, so that the agent looks at it in place of waiting for ever.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `give_up_seconds` | `21600` |
| `hang_seconds` | `600` |
| `repeat_seconds` | `1800` |

<!-- /generated -->

- `hang_seconds`: the seconds that a worker or a command stays quiet before it counts as hung.
- `repeat_seconds`: the seconds after a hang is named before it may be named again.
- `give_up_seconds`: the seconds that a watcher lives.

`docs/` holds one document per concept.
