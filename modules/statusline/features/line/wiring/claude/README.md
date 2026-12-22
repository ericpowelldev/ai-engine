# The wiring of the status line for Claude

This wiring sets Claude's status line to this module's script, which reads Claude's input and prints the groups of the parts file.

## What it hands

`connectors.py` runs one hand connector, `hand_status_line` of `status_line_setting.py`, which hands under `claude_settings`, the handoff that the settings file of Claude's wiring reads, `{"settings": {"statusLine": {"type": "command", "command": <line>}}}`. The line starts the script `status-line` of this module through the engine's entry script with `--wired` and the wired folder, with the absolute path of the parts file as its argument.

## The status line's script

`status_adapter.py` is the script `status-line` for Claude. It reads Claude's input, a JSON object, on standard input, and takes from it the facts of the session:

| Fact | From Claude's input |
|---|---|
| The folder the session started in, its working folder | `workspace.current_dir`, else `cwd` |
| The model's name | `model.display_name` |
| The effort level | `effort.level` |
| The session's identifier | `session_id` |

## The group `limits`

The hand connector `hand_limits_part` of `features/limits/wiring/claude/limits_part.py` hands the part `limits`, whose command runs the script `limits-line` of this module, `figures.py` beside it, through the engine's entry script. The script reads Claude's input on standard input and takes these figures:

| Figure | From Claude's input |
|---|---|
| The share of the context in use | `context_window.used_percentage` |
| The tokens in the context | The sum of `input_tokens`, `cache_creation_input_tokens`, and `cache_read_input_tokens` of `context_window.current_usage`, else `context_window.total_input_tokens` |
| The context's limit | The variable `CLAUDE_CODE_AUTO_COMPACT_WINDOW` when it is a number above zero, else `context_window.context_window_size` |
| The five-hour and seven-day limits | `used_percentage` and `resets_at` of `rate_limits.five_hour` and `rate_limits.seven_day` |

## Groups and width

Each handed group's command receives the input as it is. The width of a line is the variable `COLUMNS` less `SIDE_SPACING_COLUMNS` of `status_adapter.py`, the columns that Claude keeps beside the status line; without a usable `COLUMNS`, every group shares one line. Input that is no JSON object gives no facts, so only the handed groups show. The script always exits 0 and prints nothing but the lines of groups.

## Claude's features it uses

- The `statusLine` setting of Claude's settings, of the type `command`.
- The JSON input that Claude gives a status line's command, with the fields named above.
- The variable `CLAUDE_CODE_AUTO_COMPACT_WINDOW`.
- The variable `COLUMNS` in the status line's command, for the terminal's width.
