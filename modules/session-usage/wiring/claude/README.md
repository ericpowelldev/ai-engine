# The wiring of session-usage for Claude

This wiring runs the collector on the Claude events that end a turn, a subagent, and a session, and hands the status line the part `usage`, which shows the context and the rate limits from Claude's status line input. A subagent is the worker of the module's neutral event.

## What it hands

`connectors.py` runs two connectors:

- **`hand_usage_part` of `usage_part.py`**, a hand connector, hands the part `usage` in the form `status_line_part` of the engine's library, whose command starts the script `status-line` of this module through the engine's entry script with `--wired` and the wired folder.
- **`hand_usage_hooks` of `usage_hooks.py`**, a read connector, hands under `claude_settings`, the handoff that the settings file of Claude's wiring reads, the hooks that start the script `collect` with a wait for the ledger's lock. It hands them only when a transcript reader is handed for the brand `claude`; the shared wiring reports a missing one.

| Event | How it runs | Its time limit | Its wait for the lock |
|---|---|---|---|
| `Stop`, `SubagentStop` | In the background (`async`) | `HOOK_TIMEOUT_SECONDS` | `LOCK_WAIT_SECONDS` |
| `SessionEnd` | Waited for | `SESSION_END_TIMEOUT_SECONDS` | `SESSION_END_LOCK_WAIT_SECONDS` |

The constants are those of `usage_hooks.py`. The hook of `SessionEnd` is waited for, since a session in print mode stops a background hook that still runs when it ends: that hook is what puts the last turn in the ledger, and its wait for the lock stays well under its time limit.

## The collector's action

`collect_event.py` is the script `collect` for Claude. It reads the hook's JSON input on standard input:

- `Stop` and `SessionEnd` give the end of a turn, from `session_id` and `transcript_path`.
- `SubagentStop` with `agent_transcript_path` gives a worker that ended: its transcript, `agent_id`, and its type from `agent_type`, else from the subagent's metadata beside its transcript. The metadata's `toolUseId` names the call that launched the subagent. The metadata is read through the transcript reader's `read_worker_meta`, one of the functions that the engine's library names for a reader: `load_reader` refuses a reader that lacks it.

It prints nothing and always exits 0, so it never holds a session up or blocks it.

## The status line's part

`status_line.py` is the script `status-line` for Claude. It reads Claude's status line input on standard input and prints the part `usage`:

| Figure | From Claude's input |
|---|---|
| The share of the context in use | `context_window.used_percentage` |
| The tokens in the context | The sum of `input_tokens`, `cache_creation_input_tokens`, and `cache_read_input_tokens` of `context_window.current_usage`, else `context_window.total_input_tokens` |
| The context's limit | The variable `CLAUDE_CODE_AUTO_COMPACT_WINDOW` when it is a number above zero, else `context_window.context_window_size` |
| The five-hour and seven-day limits | `used_percentage` and `resets_at` of `rate_limits.five_hour` and `rate_limits.seven_day` |

Input that is no JSON object prints nothing, and the script always exits 0.

## Claude's features it uses

- The hook events `Stop`, `SubagentStop`, and `SessionEnd`, with their input fields named above, and the hook options `async` and `timeout`.
- Claude's transcripts of a session and of its subagents, and a subagent's metadata file, read through the transcript reader handed for Claude.
- The JSON input that Claude gives a status line's command, and the variable `CLAUDE_CODE_AUTO_COMPACT_WINDOW`.
