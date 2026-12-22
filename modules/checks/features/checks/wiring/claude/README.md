# The wiring of checks for Claude

For the brand `claude`, the checks of one event and matcher become one hook of Claude: a command that Claude runs at that event, whose answer can stop the action or add context for the agent. The module's `docs/checks.md` describes the checks, which are the same for every brand.

## The values of `when` as Claude's events

| Value of `when` | Event | Matcher |
|---|---|---|
| `session_start` | `SessionStart` | None |
| `prompt` | `UserPromptSubmit` | None |
| `before_write` | `PreToolUse` | `WRITE_MATCHER` of `when_events.py`, the tools that write a file |
| `after_write` | `PostToolUse` | `WRITE_MATCHER` |
| `before_shell` | `PreToolUse` | `SHELL_MATCHER`, the tool that runs a shell command |
| `after_shell` | `PostToolUse` | `SHELL_MATCHER` |
| `session_end` | `SessionEnd` | None |

## The hook

`check_hooks.py` hands each hook under `claude_settings`:

```json
{"settings": {"hooks": {"PreToolUse": [{"matcher": "<matcher>", "hooks": [{"type": "command", "command": "<line>", "timeout": <seconds>}]}]}}}
```

- The command starts the module's script `check` on the declaration's absolute path, through the engine's entry script with `--wired`. `event_run_line` of `lib/runs/runs.py` builds the line, so the action goes on when the engine's folder has moved.
- The hook's `timeout` is the option `timeout_seconds` plus `HOOK_TIMEOUT_MARGIN_SECONDS`, so a slow script is stopped before Claude stops the hook.

## The answer

`check_adapter.py` reads the hook's JSON on standard input and builds the action:

- **The file:** `tool_input.file_path`, else `tool_input.notebook_path`.
- **The command:** `tool_input.command`.
- **The project's folder:** the variable `CLAUDE_PROJECT_DIR`, else the input's `cwd`.
- **The session's identifier:** `session_id`.

| Outcome of the hook's checks | Answer |
|---|---|
| All pass | Nothing |
| A block at `PreToolUse` | `hookSpecificOutput` with `permissionDecision` `deny` and the messages as its reason |
| A block at `PostToolUse` or `UserPromptSubmit` | A top-level `decision` of `block` with the messages as its `reason` |
| Any other message at `PreToolUse`, `PostToolUse`, `UserPromptSubmit`, or `SessionStart` | `hookSpecificOutput` with the messages as `additionalContext` |
| A message at any other event | The messages on standard error |

The adapter always exits 0, and whatever goes wrong inside it prints one line.
