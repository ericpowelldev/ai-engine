# The wiring of session-wrap for Claude

This wiring starts the cold wrap's watcher at each prompt of a Claude session, in the background, through the wake adapter that a loaded module hands for Claude. The procedures `wrap` and `cold-wrap` and the scripts need no wiring of their own.

## What it reads and hands

`connectors.py` runs one read connector, `hand_cold_wrap_hook` of `cold_wrap_hook.py`, in the read phase, so that every module has handed its values before it:

1. It takes the last value handed under `claude_wake` that holds a text `command` and an object `handler`: the line that starts the wake adapter, and the fields of a hook handler that runs in the background and wakes the session. Without one, it is a wiring issue.
2. It writes the watcher's settings file through the shared wiring, which reads the transcript reader handed for the brand `claude` (`docs/cold-wrap-watcher.md`).
3. When both succeed, it hands under `claude_settings`, the handoff that the settings file of Claude's wiring reads, a hook of the event `UserPromptSubmit` whose handler is the handed `handler` with:
   - `command`: the handed `command`, then the absolute path of `cold_wrap_watcher.py`, the wired folder, and the module's entry name, each quoted for a shell;
   - `timeout`: `give_up_seconds`, rounded up, plus `TIMEOUT_MARGIN_SECONDS` of `cold_wrap_hook.py`, since Claude stops a background handler at its timeout and the watcher ends on its own before then.

## The watcher file

`cold_wrap_watcher.py` is the watcher that the wake adapter loads and calls with the hook's input. It takes `session_id` and `transcript_path` from that input and runs the module's neutral watcher on them. The message that the watcher gives is passed by the wake adapter to the session, which wakes it.

## Claude's features it uses

- The hook event `UserPromptSubmit` and its input fields `session_id` and `transcript_path`.
- A command hook handler that runs in the background and wakes an idle session, as the handed `handler` sets it, with its `timeout`.
- Claude's transcript of a session, read through the transcript reader handed for Claude.
