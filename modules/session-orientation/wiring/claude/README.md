# The wiring of session-orientation for Claude

This wiring prints the orientation report into a Claude session when it starts, lets the agent run the script `report` with no permission prompt, and names Claude's instruction file of a project for the part `entry documents`.

## What it hands

`connectors.py` runs two hand connectors of `session_start_hook.py`:

- **The settings entry**, handed under `claude_settings` as `{"settings": <object>}`, the handoff that the settings file of Claude's wiring reads:
  - a hook of the event `SessionStart`, with no matcher, so it runs for every way a session starts. Its command starts the script `session-start` of this module through the engine's entry script with `--wired` and the wired folder, and its time limit is `HOOK_TIMEOUT_SECONDS`, which leaves room for a whole wiring run;
  - the allow rules `Bash(<line>)` and `Bash(<line> *)` of the line that starts the script `report`, both as a shell quotes its paths and with the entry script's path and the wired folder in double quotes, as an agent often types it.
- **The instruction file**, `CLAUDE.md`, handed under `instruction_files` as `{"name": "CLAUDE.md"}`, which this module's shared wiring reads, so the part `entry documents` lists it before `README.md`.

## The action at the start of a session

`session_start.py` is the script `session-start` for Claude. It reads the hook's JSON event on standard input and takes three fields:

| Field | What it gives |
|---|---|
| `cwd` | The folder the session works in, which the part `entry documents` and every script part receive |
| `session_id` | The session's identifier, set for every script part |
| `source` | How the session starts |

The profile is wired again first, except when the session's variable `ENGINE_LAUNCHED_WIRED_FOLDER` names this wired folder (the launcher started the session and wired it a moment before) and `source` is one of `LAUNCHED_SOURCES`, the ways a session starts right after a launch. A session that is cleared or compacted, or that no launcher started, is wired again.

The script prints the report on standard output, which Claude adds to the session's context, cut to `OUTPUT_LIMIT`, the most that Claude takes from one hook's output. It always exits 0: a hook without a wired folder, an event without `cwd`, or a report that cannot be made prints one line in place of the report, and the session starts.

## Claude's features it uses

- The hook event `SessionStart` and its input fields `cwd`, `session_id`, and `source`.
- A command hook's standard output, which enters the session's context, and the hook's `timeout`.
- The `permissions.allow` rules of Claude's settings, in the form `Bash(<command>)`.
- `CLAUDE.md`, the instruction file that Claude reads at the root of a project.
