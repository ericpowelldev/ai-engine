# The wiring of session-values for Claude

This wiring gives a Claude session's identifier to every later command of the session, makes the session's folder when the session starts, and lets the agent run the scripts `get` and `set` with no permission prompt.

## What it hands

`connectors.py` runs one hand connector, `hand_session_start` of `session_start_hook.py`, which hands under `claude_settings`, the handoff that the settings file of Claude's wiring reads, `{"settings": <object>}` with:

- a hook of the event `SessionStart`, with no matcher, so it runs for every way a session starts. Its command starts the script `session-start` of this module through the engine's entry script with `--wired` and the wired folder, with the profile's state folder as its argument, and its time limit is `HOOK_TIMEOUT_SECONDS` of `session_start_hook.py`;
- the allow rules `Bash(<line>)` and `Bash(<line> *)` of the lines that start the scripts `get` and `set`, each both as a shell quotes its paths and with the entry script's path and the wired folder in double quotes, as an agent often types it.

## The action at the start of a session

`session_start.py` is the script `session-start` for Claude. It reads the hook's JSON event on standard input and takes `session_id`. When that is a valid identifier, it:

1. appends `export ENGINE_SESSION_ID=<identifier>`, quoted for a shell, to the file that the variable `CLAUDE_ENV_FILE` names, whose exports Claude gives to every later command of the session;
2. makes the session's folder in the state folder that its argument names, leaving an existing one as it is.

It prints nothing and always exits 0, so the session never sees it: an event without a valid identifier, a missing `CLAUDE_ENV_FILE`, or a file or folder that cannot be written is passed over.

## Claude's features it uses

- The hook event `SessionStart` and its input field `session_id`.
- `CLAUDE_ENV_FILE`, the file in which a hook of the start of a session sets the environment of the session's later commands.
- The `permissions.allow` rules of Claude's settings, in the form `Bash(<command>)`.
