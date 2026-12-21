# The wiring of session-orientation for Claude

This wiring prints the orientation report into a Claude session when it starts, and names Claude's instruction file of a project for the part `entry documents`.

## What it hands

`connectors.py` runs two hand connectors of `session_start_hook.py`:

- **The settings entry**, handed under `claude_settings` as `{"settings": <object>}`, the handoff that the settings file of Claude's wiring reads:
  - a hook of the event `SessionStart`, with no matcher, so it runs for every way a session starts. Its command starts the script `session-start` of this module through the engine's entry script with `--wired` and the wired folder, which the script reads from the environment that `--wired` sets, and its time limit is `HOOK_TIMEOUT_SECONDS`, which leaves room for every script part of the report.
- **The instruction file**, `CLAUDE.md`, handed under `instruction_files` as `{"name": "CLAUDE.md"}`, which this module's shared wiring reads, so the part `entry documents` lists it before `README.md`.

## The action at the start of a session

`session_start.py` is the script `session-start` for Claude. It reads the hook's JSON event on standard input and takes two fields:

| Field | What it gives |
|---|---|
| `cwd` | The folder the session started in, its working folder, which the part `entry documents` and every script part receive |
| `session_id` | The session's identifier, set for every script part |

Whichever way the session starts, the report shows the issues that the wiring's log holds; the action wires nothing and writes nothing.

The script prints the report on standard output, which Claude adds to the session's context, cut to `OUTPUT_LIMIT`, the most that Claude takes from one hook's output. It always exits 0: a hook without a wired folder, an event without `cwd`, or a report that cannot be made prints one line in place of the report, and the session starts.

## Claude's features it uses

- The hook event `SessionStart` and its input fields `cwd` and `session_id`.
- A command hook's standard output, which enters the session's context, and the hook's `timeout`.
- `CLAUDE.md`, the instruction file that Claude reads at the root of a project.
