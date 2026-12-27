# Scripts

Each script starts through the engine's entry script, as `engine.py run engine:modules/session <script> [arguments...]`, where `<script>` is a name in `module.json` or the path of a file in a `scripts/` folder. It runs in a session, or with the session's wired folder in `ENGINE_WIRED_FOLDER`. The session is the one that `--session` names, else the one that `ENGINE_SESSION_ID` names.

| Script | What it does |
|---|---|
| `get [<name>] [--session <id>]` | Prints one value of the session, or every value |
| `set <name> <value> [--session <id>]` | Keeps one value of the session |
| `notes append [<text>] [--session <id>]` | Adds a dated entry to the session's notes, `notes.md` in its folder, from the text or from standard input |
| `notes show [--session <id>]` | Prints the session's open notes, or else those of the latest earlier session that started in the same folder, with the session's identifier and the file's path first; with none, nothing. It writes nothing |
| `notes close [--session <id>]` | Renames the session's notes file, so that the notes are no longer open. No closed file is written over |
| `entry-documents <file name>...` | Prints the part `entry documents` for the working folder |
| `session-start <feature>...` | The action at the start of a session, in the agent's own form |
| `summary-instructions` | Prints the instructions for the summary of a compaction |
| `content/skills/orient/scripts/report.py [<folder>]` | Prints the orientation report for the folder, else the working folder, from the wiring's log, writing nothing |
| `content/skills/wrap/scripts/wrap_state.py [--folder <folder> ...] [--session <id>] [--hours <hours>]` | Prints when the session began, the session's values, and the files changed since it began in the working folder and in each `--folder`. With no session, it lists the files changed in the last `--hours` hours. It skips dot folders (a project's `.module/` excepted), wired folders, the sessions folder, and links, and changes nothing |

`get`, `set`, and `report.py` exit with `USAGE_EXIT_CODE` of `baseline/features/entry/script_output.py` and a message when the session, the wired folder, or a value's name cannot be used, and `set` with `FAILURE_EXIT_CODE` of the same file when the value cannot be written. `wrap_state.py` and `notes` exit with `NO_SESSION_EXIT_CODE` of `features/wrap/session_folder.py` when the session cannot be used, and `notes` with `EMPTY_TEXT_EXIT_CODE` when the text is empty, `NO_NOTES_EXIT_CODE` when `close` finds no notes, and `FAILURE_EXIT_CODE` when the notes cannot be written or renamed. `show` needs no session: without an identifier it prints the latest open notes of the working folder.
