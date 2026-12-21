# Scripts

Each script starts through the engine's entry script, as `engine.py run engine:modules/session-values <script> [arguments]`, in a session or with the session's wired folder in `ENGINE_WIRED_FOLDER`.

| Script | What it does |
|---|---|
| `get [<name>] [--session <id>]` | Prints one named value of the session, or every value as `name: value` lines. An unknown name prints nothing. The orientation report runs it as a script part |
| `set <name> <value> [--session <id>]` | Keeps one named value of the session and prints it as `name: value` |
| `session-start <state folder>` | The action at the start of a session, in the agent's own form: it reads the event, exports the session's identifier, and makes the session's folder |

`--session` names another session than the one the script runs in.
