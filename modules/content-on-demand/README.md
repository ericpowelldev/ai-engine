# content-on-demand

Loading content when the work reaches it. A session gets a pointer to each piece of content loaded on demand, a line added to each prompt, a loaded log of the pieces it loads, and a guard that stops a file write until the pieces that govern the file are loaded.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `file_pointers` | `true` |
| `guard` | `true` |
| `loaded_log` | `true` |
| `loaded_log_keep_days` | `7` |
| `pointer_line` | `"Before you work on this file, load {name}."` |
| `prompt_line` | `true` |
| `prompt_line_text` | `"Before you work on a file, load the piece that its pointer names."` |

<!-- /generated -->

- `file_pointers`: whether a pointer file is written for each piece with file patterns.
- `pointer_line`: the line of a pointer file, where `{name}` stands for the piece's name.
- `prompt_line`: whether a line is added to each prompt.
- `prompt_line_text`: the line added to each prompt.
- `loaded_log`: whether the pieces a session loads are logged.
- `loaded_log_keep_days`: the days a loaded log is kept after its last change, a whole number of 1 or more.
- `guard`: whether file writes are guarded. Without the loaded log, the guard is off, with a wiring issue.

`docs/` holds one document per concept.
