# The hook at the start of a Claude session

One hook of the event `SessionStart` does the work of the features `values`, `cleanup`, and `orientation`, in that order. It has no matcher, so it runs for every way a session starts.

## What it hands

`connectors.py` runs the hand connector `hand_session_start` of `session_start_hook.py`, which hands the hook under `claude_settings` as `{"settings": <object>}`. The first of the three features that is on hands it, so it is handed once. Its command starts the script `session-start` through the engine's entry script with `--wired` and the wired folder, with the name of each of the three features that is on, and for `cleanup` the argument `--unused-days=<days>` of the option `cleanup.unused_days`. The time limit is `REPORT_TIMEOUT_SECONDS` when the report is printed, which leaves room for every script part, else `EXPORT_TIMEOUT_SECONDS`, and `CLEANUP_TIMEOUT_SECONDS` more with `cleanup`.

## The action at the start of a session

`session_start.py` reads the hook's JSON event on standard input and always exits 0.

| Field | What it gives |
|---|---|
| `session_id` | The session's identifier |
| `cwd` | The folder the session started in, its working folder |
| `transcript_path` | The file of the session's transcript |

For `values`, when the identifier is valid, it:

1. appends `export ENGINE_SESSION_ID=<identifier>`, quoted for a shell, to the file that the variable `CLAUDE_ENV_FILE` names, whose exports Claude gives to every later command of the session;
2. makes the session's folder in the sessions folder that the places file of the wired folder names, leaving an existing one as it is;
3. writes the session's origin there (`docs/values.md`): the `cwd` of the session's first start that gives one, and the latest `transcript_path`.

An event without a valid identifier, a missing `CLAUDE_ENV_FILE`, or a file or folder that cannot be written is passed over.

For `cleanup`, it then calls `../../../cleanup/cleanup.py` with the event's `session_id` (`docs/cleanup.md`). Any problem of it is passed over.

For `orientation`, it then prints the report on standard output, which Claude adds to the session's context, cut to `OUTPUT_LIMIT`, the most that Claude takes from one hook's output, with a notice at the end of a cut text (`docs/report.md`). A hook without a wired folder, an event without `cwd`, or a report that cannot be made prints one line in place of the report, and the session starts. The action wires nothing.

## Claude's features it uses

- The hook event `SessionStart` and its input fields `cwd`, `session_id`, and `transcript_path`.
- `CLAUDE_ENV_FILE`, the file in which a hook of the start of a session sets the environment of the session's later commands.
- A command hook's standard output, which enters the session's context, and the hook's `timeout`.
