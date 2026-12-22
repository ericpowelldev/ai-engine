# The cold wrap in a Claude session

This wiring starts the cold wrap's watcher at each prompt of a Claude session, in the background, through the wake adapter that a loaded module hands for Claude. The skills `wrap` and `cold-wrap` and their scripts need no wiring of their own.

## What it reads and hands

`connectors.py` runs one read connector, `hand_cold_wrap_hook` of `cold_wrap_hook.py`, in the read phase, so that every module has handed its values before it:

1. It takes the wake adapter handed under `claude_wake`. Without one, it is a wiring issue.
2. It writes the watcher's settings file, reading the transcript reader handed for the brand `claude` (`docs/cold-wrap-watcher.md` of the module).
3. When both succeed, it hands under `claude_settings`, the handoff that the settings file of Claude's wiring reads, a hook of the event `UserPromptSubmit`, built as `lib/docs/watchers.md` states, with `cold_wrap_watcher.py` as the watcher file.

## The watcher file

`cold_wrap_watcher.py` is the watcher that the wake adapter loads and calls with the hook's input. It takes `session_id` and `transcript_path` from that input and runs the module's neutral watcher on them. The message that the watcher gives is passed by the wake adapter to the session, which wakes it.

## Claude's features it uses

- The hook event `UserPromptSubmit` and its input fields `session_id` and `transcript_path`.
- A command hook handler that runs in the background and wakes an idle session, as the handed `handler` sets it, with its `timeout`.
- Claude's transcript of a session, read through the transcript reader handed for Claude.
