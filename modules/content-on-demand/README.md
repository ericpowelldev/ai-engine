# content-on-demand

Loading content when the work reaches it: the pointers to each piece of content loaded on demand, a line added to each prompt, the loaded log of the pieces a session loads, and the guard that stops a file write until the pieces that govern the file are loaded.

- `module.json` declares the module, its options, and its scripts.
- `utils/` holds the neutral code of loading on demand and the code of the module's script.
- `wiring/shared/` hands the pointers and writes the files of loading on demand, for every brand.
- `wiring/<brand>/` hands the actions at that brand's agent events, and holds the scripts that read the input of those events.
- `docs/` explains what a wiring does, the files of loading on demand, and file patterns, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

| Option | What it sets |
|---|---|
| `file_pointers` | Whether the pointer files are written |
| `pointer_line` | The line of a pointer file, where `{name}` stands for the piece's name |
| `prompt_line` | Whether a line is added to each prompt |
| `prompt_line_text` | The line added to each prompt |
| `loaded_log` | Whether a session's loaded pieces are logged |
| `loaded_log_keep_days` | The days a loaded log is kept after its last change, a whole number of 1 or more |
| `guard` | Whether file writes are guarded. Without the loaded log, the guard is off with a wiring issue |

An option of the wrong form is a wiring issue, and its default applies.

## Scripts

Each script is started through the engine's entry script, `run.sh run --wired <wired folder> <entry name> <script> <arguments>`. The wiring of a brand writes these lines into that agent's settings, each stating the wired folder it is written into, so that it works in a session that no launcher started.

| Script | Arguments | What it does |
|---|---|---|
| `prompt-line` | The file of the line | Prints the line, and nothing for a missing or empty file |
| `loaded-log` | The state folder | Adds the loaded name of the event's input to the session's loaded log |
| `guard` | The state folder, the pieces file | Stops the write of the event's input when a piece that governs the file is not loaded |
| `session-start` | The state folder, the days a loaded log is kept | Clears the loaded logs that the session's start calls for |

Every script exits 0 when it has nothing to do or meets a problem, so that it never stops the work; only the guard's stop of a write differs.

## Forms handed and read

- `on_demand_pointers` is handed: whether a file that points to a piece with file patterns is written, and its line, where `{name}` stands for the piece's name. It is turned on by `file_pointers`, with the line `pointer_line`.
