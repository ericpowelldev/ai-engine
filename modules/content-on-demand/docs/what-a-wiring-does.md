# What a wiring does

| Part | What it does | Turned on by |
|---|---|---|
| The pointers | Hands the form `on_demand_pointers`: whether a file that points to a piece with file patterns is written, and its line, where `{name}` stands for the piece's name | `file_pointers`, with the line `pointer_line` |
| The line added to each prompt | Writes the line into the wired folder at `<entry name>/prompt-line.txt`, and the script `prompt-line` prints it at each prompt | `prompt_line`, with the text `prompt_line_text` |
| The loaded log | Adds the name of each piece or procedure the session loads to `loaded-log.json` in the session's folder, under a lock beside it, so that calls at once keep every name. A worker's call adds nothing. At a clear or a compaction, the session's log is removed; at a new session's start, every log older than `loaded_log_keep_days` days is removed | `loaded_log` |
| The guard | Writes the pieces file at `<entry name>/pieces.json` with the file patterns of each piece loaded on demand. Before a file write, the file's path relative to the project's folder is matched against the patterns, and the write is stopped with a line that names each piece the loaded log lacks. A worker's call and any problem of the guard let the write pass. On macOS, paths match without regard to case | `guard`, which needs `loaded_log` |
