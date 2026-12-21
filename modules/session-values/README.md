# session-values

The values that a session keeps: named texts in the session's own folder of the profile's state folder, which the session's scripts and procedures read and write while it runs.

- `module.json` declares the module and its scripts.
- `utils/` holds the code of the module's scripts.
- `wiring/<brand>/`, one folder per supported brand, holds the action at the start of a session in that agent's form and hands it, with the rules that let the agent run `get` and `set` with no permission prompt, to that brand's settings file. Its `README.md` documents that brand's wiring.
- `docs/` explains the session's identifier, the session's values, and how a script finds the session, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.

## Options

This module has no options.

## Scripts

Each starts through the engine's entry script, as `run.sh run <entry name> <script> [arguments]`, in a session or with the session's wired folder in `ENGINE_WIRED_FOLDER`.

| Script | What it does |
|---|---|
| `get [<name>] [--session <id>]` | Prints one named value of the session, or every value as `name: value` lines. An unknown name prints nothing |
| `set <name> <value> [--session <id>]` | Keeps one named value of the session and prints it as `name: value` |
| `session-start <state folder>` | The action at the start of a session, in the agent's own form: it reads the event, exports the session's identifier, and makes the session's folder |

A value's name is lower case letters, digits, hyphens, and underscores. `--session` names another session than the one the script runs in.
