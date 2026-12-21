# agent-claude

The wiring of one brand of agent, the brand that this module is named for. It does nothing until a profile names that brand.

- `module.json` declares the module, its options, and its script.
- `wiring/<brand>/` holds the wiring for the brand: the exact start of the brand, each file the wiring writes, the settings merge, the installing of add-ons, the shape of each of the brand's handoffs, and the script `wake`.
- `docs/` explains what the wiring writes and installs, one document per topic.
- `MAINTENANCE.md` says how the module is tested and which forms other modules rely on.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

The defaults are in `module.json`.

| Option | What it does |
|---|---|
| `install_plugins` | Whether the enabled add-ons are installed |
| `plugin_install_seconds` | The time budget of all installs in one wiring |

## Scripts

| Script | What it does |
|---|---|
| `wake` | Runs a watcher on an event's input and wakes an idle session with the watcher's message |

It starts through the engine's entry script, as `run.sh run <entry name> wake`, with the line that the brand's wake handoff gives.

## Forms handed and read

When a profile is wired for the brand, the module's `wiring/<brand>/`:

- hands the launch facts: the agent's program, and the variable that points the program and its desktop app to the wired folder.
- reads the pointers of content on demand in the handed form `on_demand_pointers`, the last one handed winning: when they are off, no pointer file is written, and when they are on, each pointer file holds the handed line. With no pointers handed, each pointer file holds the module's default line.
- states the measured loads of what it writes: a procedure's description and body apart, a piece's description and body apart, and each piece of the always-on text apart, each counted to the module that brought the text.
- merges the settings entries that any module's wiring for the brand hands under the brand's settings handoff, writes the agent's settings file once, and hands the written settings.
- hands the place of its transcript reader, which reads a session's transcript into the neutral model of `lib/transcripts`.
- hands the brand's wake handoff: the line that starts its wake adapter (the script `wake`, which runs a watcher on an event's input and wakes an idle session with the watcher's message), and the fields of an event handler that wakes, so that a module's wiring for the brand builds the settings entry of its watcher.

The names of the brand's handoffs, files, and variables are in `wiring/<brand>/`.
