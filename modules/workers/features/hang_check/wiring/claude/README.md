# The hang check for Claude

This wiring runs the hang check's watcher, in the background, on the Claude events that tell of a session's process, its subagents, and its background tasks, through the wake adapter that a loaded module hands for Claude. A subagent is the worker of the neutral event, and every other background task is its background task.

## What it reads and hands

`connectors.py` runs one read connector, `hand_hang_hooks` of `hang_hooks.py`, in the read phase, so that every module has handed its values before it:

1. It takes the wake adapter handed under `claude_wake`. Without one, it is a wiring issue.
2. It writes the watcher's settings file, reading the transcript reader handed for the brand `claude` (`docs/hang-check.md`).
3. When both succeed, it hands under `claude_settings`, the handoff that the settings file of Claude's wiring reads, one hook for each event of `HOOK_EVENTS` (`SessionStart`, `Stop`, `SubagentStart`, and `SubagentStop`), each built as `lib/docs/watchers.md` states, with `hang_watcher.py` as the watcher file.

## The watcher file

`hang_watcher.py` is the watcher that the wake adapter loads and calls with each hook's input. It turns the input into the neutral event:

| Neutral field | From the hook's input |
|---|---|
| `session_id` | `session_id` |
| `transcript` | `transcript_path` |
| `new_process` | `hook_event_name` is `SessionStart` and `source` is one of `NEW_PROCESS_SOURCES` |
| `worker_started` | `agent_id`, when `hook_event_name` is `SubagentStart` |
| `worker_stopped` | `agent_id`, when `hook_event_name` is `SubagentStop` |
| `running_tasks` | The `id` of each item of `background_tasks` whose `status` is `running` and whose `type` is not `subagent`, with the item's `command`, or an empty text when it has none, when the input has that list |

Every type counts, such as `shell`, `monitor`, `workflow`, `teammate`, `cloud session`, `MCP task`, a type the check does not know, and a task with none. A `subagent` task is left out, since the subagent has a record of its own as a worker.

It then runs the neutral watcher on that event. The message that the watcher gives is passed by the wake adapter to the session, which wakes it.

## Claude's features it uses

- The hook events `SessionStart`, `Stop`, `SubagentStart`, and `SubagentStop`, and their input fields named above.
- A command hook handler that runs in the background and wakes an idle session, as the handed `handler` sets it, with its `timeout`.
- Claude's transcripts of a session and of its subagents, read through the transcript reader handed for Claude, which also gives the output file of each background task they started.
