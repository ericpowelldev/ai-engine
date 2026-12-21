# The wiring of session-hang-check for Claude

This wiring runs the hang check's watcher, in the background, on the Claude events that tell of a session's process, its subagents, and its background tasks, through the wake adapter that a loaded module hands for Claude. A subagent is the worker of the module's neutral event, and a background task is its background command.

## What it reads and hands

`connectors.py` runs one read connector, `hand_hang_hooks` of `hang_hooks.py`, in the read phase, so that every module has handed its values before it:

1. It takes the last value handed under `claude_wake` that holds a text `command` and an object `handler`: the line that starts the wake adapter, and the fields of a hook handler that runs in the background and wakes the session. Without one, it is a wiring issue.
2. It writes the watcher's settings file through the shared wiring, which reads the transcript reader handed for the brand `claude` (`docs/watcher.md`).
3. When both succeed, it hands under `claude_settings`, the handoff that the settings file of Claude's wiring reads, one hook for each event of `HOOK_EVENTS` (`SessionStart`, `Stop`, `SubagentStart`, and `SubagentStop`), each with the handed `handler` and:
   - `command`: the handed `command`, then the absolute path of `hang_watcher.py`, the wired folder, and the module's entry name, each quoted for a shell;
   - `timeout`: `give_up_seconds`, rounded up, plus `TIMEOUT_MARGIN_SECONDS` of `hang_hooks.py`, since Claude stops a background handler at its timeout and the watcher ends on its own before then.

## The watcher file

`hang_watcher.py` is the watcher that the wake adapter loads and calls with each hook's input. It turns the input into the module's neutral event:

| Neutral field | From the hook's input |
|---|---|
| `session_id` | `session_id` |
| `transcript` | `transcript_path` |
| `new_process` | `hook_event_name` is `SessionStart` and `source` is one of `NEW_PROCESS_SOURCES` |
| `worker_started` | `agent_id`, when `hook_event_name` is `SubagentStart` |
| `worker_stopped` | `agent_id`, when `hook_event_name` is `SubagentStop` |
| `running_commands` | The `id` of each item of `background_tasks` whose `status` is `running`, when the input has that list |

It then runs the module's neutral watcher on that event. The message that the watcher gives is passed by the wake adapter to the session, which wakes it.

## Claude's features it uses

- The hook events `SessionStart`, `Stop`, `SubagentStart`, and `SubagentStop`, and their input fields named above.
- A command hook handler that runs in the background and wakes an idle session, as the handed `handler` sets it, with its `timeout`.
- Claude's transcripts of a session and of its subagents, read through the transcript reader handed for Claude.
