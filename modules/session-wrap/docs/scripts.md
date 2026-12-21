# The scripts

Each script starts as:

```
engine.py run engine:modules/session-wrap <script> [arguments...]
```

It runs in a session, or with the session's wired folder in `ENGINE_WIRED_FOLDER`. The session is the one that `--session` names, else the one that `ENGINE_SESSION_ID` names.

| Script | What it does |
|---|---|
| `wrap-state [--folder <folder> ...] [--session <id>] [--hours <hours>]` | Prints when the session began, the session's values, and the files changed since it began in the folder the session started in, its working folder, and in each `--folder`. With no session, it lists the files changed in the last `--hours` hours. It skips dot folders (a project's `.module/` excepted), wired folders, the state folder, and links. It changes nothing, and exits with `USAGE_EXIT_CODE` of `baseline/scripts/script_output.py` when the session it names cannot be used |
| `notes append [<text>] [--session <id>]` | Adds a dated entry to `notes.md` in the session's folder of the state folder, from the text or from standard input. It exits with `USAGE_EXIT_CODE` of `baseline/scripts/script_output.py` when there is no session, and with `FAILURE_EXIT_CODE` of the same file when the text is empty |
