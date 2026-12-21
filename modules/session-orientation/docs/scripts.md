# Scripts and the procedure

Each script starts through the engine's entry script, as `engine.py run engine:modules/session-orientation <script> [arguments]`.

| Script | What it does |
|---|---|
| `report [<folder>]` | In a session, prints the report for the folder, else the working folder, from the wiring's log, writing nothing |
| `entry-documents <file name>...` | Prints the part `entry documents` for the working folder |
| `session-start <wired folder>` | The action at the start of a session, in the agent's own form |

The procedure `orient` prints the orientation report again, and has the agent read it and tell the architect of each wiring issue.
