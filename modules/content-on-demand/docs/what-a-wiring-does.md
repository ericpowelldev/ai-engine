# What a wiring does

| Part | What it does | Turned on by |
|---|---|---|
| The pointers | Hands the form `on_demand_pointers`: whether a file that points to a piece with file patterns is written, and its line, where `{name}` stands for the piece's name | `file_pointers`, with the line `pointer_line` |
| The line added to each prompt | Writes the line into the wired folder at `<module key>/prompt-line.txt`, and the script `prompt-line` prints it at each prompt | `prompt_line`, with the text `prompt_line_text` |
| The loaded log | Adds the name of each piece or procedure the session loads to the session's loaded log (`loading-files.md`). A worker's call adds nothing | `loaded_log` |
| The guard | Writes the pieces file, and before a file write stops it while a piece that governs the file is not loaded (`loading-files.md`, *The guard's check*). A worker's call lets the write pass | `guard`, which needs `loaded_log` |

An option of the wrong form takes its default, with a wiring issue.
