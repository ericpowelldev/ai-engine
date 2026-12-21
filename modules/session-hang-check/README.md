# session-hang-check

The hang check: a watcher that wakes a session when one of its workers or one of its background commands has hung, so that the agent looks at it instead of waiting for ever.

- `module.json` declares the module and its options.
- `utils/` holds the neutral code of the module's watcher.
- `wiring/shared/` writes the watcher's settings file for any brand.
- `wiring/<brand>/`, one folder per supported brand, holds the watcher file that turns that agent's events into the watcher's neutral event, and the hooks that run it through that brand's wake adapter. Its `README.md` documents that brand's wiring.
- `docs/` explains what counts as hung, the message, and how the watcher works, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it sets |
|---|---|
| `hang_seconds` | How long a worker or a command stays quiet before it counts as hung |
| `repeat_seconds` | How long after a hang is named it may be named again |
| `give_up_seconds` | How long a watcher lives |

Each is a number of seconds above zero. The defaults are in `module.json`. An option of another form is a wiring issue, and no hang check is wired.

## Forms handed and read

### The transcript reader it reads

The place of a transcript reader handed for the brand being wired, in the form `transcript_reader` of the engine's library: the brand and the absolute path of a Python file that reads that brand's transcripts into the library's neutral model, with each worker's transcript. When several are handed for the brand, the last one counts.

### The wake adapter it reads

The brand's wake adapter, which runs a watcher and wakes the session with the watcher's message. How the brand's wiring finds it is documented in `wiring/<brand>/README.md`.

Without either, the wiring reports an issue and wires no hang check.
