# The wiring of content-type-checks for Claude

For the brand `claude`, the module turns each check that runs into a hook of Claude: a command that Claude runs at one of its events, whose answer can stop the action or add context for the agent. The checks, their `when`, the declaration, and the choice of which checks run are the same for every brand, as the module's `docs/` describes them.

## The values of `when` as Claude's events

`when_events.py` maps each value of `when` to an event of Claude, and a value of one kind of tool to the matcher of its tools:

| Value of `when` | Event | Matcher |
|---|---|---|
| `session_start` | `SessionStart` | None |
| `prompt` | `UserPromptSubmit` | None |
| `before_write` | `PreToolUse` | The constant `WRITE_MATCHER`, the tools that write a file |
| `after_write` | `PostToolUse` | The constant `WRITE_MATCHER` |
| `before_shell` | `PreToolUse` | The constant `SHELL_MATCHER`, the tool that runs a shell command |
| `after_shell` | `PostToolUse` | The constant `SHELL_MATCHER` |
| `session_end` | `SessionEnd` | None |

## The hook of each check

The hand connector `hand_check_hooks` of `check_hooks.py` writes the declaration of each check that runs, then hands one settings entry per check under `claude_settings`, the brand's handoff of entries of Claude's settings file:

```json
{"settings": {"hooks": {"PreToolUse": [{"matcher": "<matcher>", "hooks": [{"type": "command", "command": "<line> || true", "timeout": <seconds>}]}]}}}
```

- The command starts the module's script `check` of the wired folder, through the engine's entry script with `--wired`, on the declaration's absolute path. It ends in `|| true`, so a failure of the entry script never fails the action.
- The hook's `timeout` is the option `timeout_seconds` plus the margin `HOOK_TIMEOUT_MARGIN_SECONDS` of `check_hooks.py`, so the check runner stops a slow script before Claude stops the hook.
- An event without a matcher gets an entry without `matcher`.

## The adapter

The script `check` of this brand is `check_adapter.py`. When the hook runs, it reads the hook's JSON on standard input and builds the action:

- **The file:** `tool_input.file_path`, else `tool_input.notebook_path`.
- **The command:** `tool_input.command`.
- **The project's folder:** the variable `CLAUDE_PROJECT_DIR`, else the input's `cwd`.
- **The session's identifier:** `session_id`.

It runs the check through the module's check runner and answers in the form of the event:

| Outcome | Answer |
|---|---|
| A pass | Nothing |
| A blocking finding at `PreToolUse` | `hookSpecificOutput` with `permissionDecision` `deny` and the message as its reason, which stops the tool call |
| A blocking finding at `PostToolUse` or `UserPromptSubmit` | A top-level `decision` of `block` with the message as its `reason` |
| Any other finding at `PreToolUse`, `PostToolUse`, `UserPromptSubmit`, or `SessionStart` | `hookSpecificOutput` with the message as `additionalContext` |
| A finding at any other event | The message on standard error |
| A check that cannot run, or a run over its time limit | One line that says so, on standard output |

The adapter always exits 0, and whatever goes wrong inside it prints one line. A check never fails the session: only a blocking finding stops an action, through the printed answer.

## Claude's features in use

- Hooks of the settings file, with their events, matchers, and `timeout`.
- The JSON answer of a hook: `hookSpecificOutput` with `permissionDecision` or `additionalContext`, and the top-level `decision`.
- The variable `CLAUDE_PROJECT_DIR`, which Claude sets for a hook's command.
