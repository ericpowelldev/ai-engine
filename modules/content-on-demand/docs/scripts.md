# Scripts

Each script runs through the engine's entry script, as `engine.py run --wired <wired folder> <module path> <script> [arguments...]`. The wiring of a brand writes these commands into that agent's settings, each with the wired folder it is written into and the module's folder, so that a command works in a session that no launcher started. The state folder is the profile's state folder, which the wiring writes into each command; each session's loaded log sits in the session's folder inside it.

| Script | Arguments | What it does |
|---|---|---|
| `prompt-line` | The file of the line | Prints the line, and nothing for a missing or empty file |
| `loaded-log` | The state folder | Adds the loaded name of the event's input to the session's loaded log |
| `guard` | The state folder, the pieces file | Stops the write of the event's input when a piece that governs the file is not loaded |
| `session-start` | The state folder, the days a loaded log is kept | Clears the loaded logs that the session's start calls for |

Every script exits 0 when it has nothing to do or meets a problem, so that it never stops the work. Only the guard's stop of a write exits otherwise.
