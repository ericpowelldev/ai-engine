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

`check_hooks.py` hands each hook under `claude_settings`, in the read phase, when the place of the transcript reader is handed wherever its module is in the load order:

```json
{"settings": {"hooks": {"PreToolUse": [{"matcher": "<matcher>", "hooks": [{"type": "command", "command": "<line>", "timeout": <seconds>}]}]}}}
```

- The command starts the module's script `check` on the declaration's absolute path, through the engine's entry script with `--wired`. `event_run_line` of `lib/runs/runs.py` builds the line, so the action goes on when the engine's folder has moved.
- The hook's `timeout` is the option `timeout_seconds` once for each check that corrects and once for all the others together, plus `HOOK_TIMEOUT_MARGIN_SECONDS`. So a slow script is stopped before Claude stops the hook, which would lose every answer.

## The answer

`check_adapter.py` reads the hook's JSON on standard input and builds the action:

- **The file:** `tool_input.file_path`, else `tool_input.notebook_path`. A relative path is taken from the input's `cwd`.
- **The command:** `tool_input.command`.
- **The project's folder:** the variable `CLAUDE_PROJECT_DIR`, else the input's `cwd`.
- **The session's identifier:** `session_id`.
- **The worker:** `agent_id`, which Claude gives only in a hook of a subagent.
- **The agent's own input:** the whole `tool_input`, by which a pause knows an action whose new text is not known.

The facts that a check can need are read only when one does:

| Fact | Source |
|---|---|
| `old_text` | The file on the disk |
| `new_text` | `Write`: `content`. `Edit`: the file with `old_string` replaced by `new_string`, everywhere with `replace_all`. An empty `new_string` takes the newline after the old text with it, as Claude does. `MultiEdit`: each of its `edits` in order. `NotebookEdit`: not known, since it writes one cell |
| `prompt` | At `UserPromptSubmit` the input's `prompt`, which can also be the notice of a background task. At every other event the latest message in the transcript at `transcript_path`, which in a hook of a subagent is that of the main session |

**A message of the architect** is one that Claude records with the origin `human`. Claude gives that origin to no prompt of a `claude -p` call and to none of a session that an agent started, so an agent cannot speak for the architect through a session of its own. There, `prompt` is not known.

`written_text.py` gives both texts. An edit that Claude refuses has no new text: one whose `old_string` is not in the file, or is there more than once without `replace_all`.

| Outcome of the hook's checks | Answer |
|---|---|
| All pass | Nothing |
| A block or a pause at `PreToolUse` | `hookSpecificOutput` with `permissionDecision` `deny` and the messages as its reason |
| A block at `PostToolUse` or `UserPromptSubmit` | A top-level `decision` of `block` with the messages as its `reason` |
| Any other message at `PreToolUse`, `PostToolUse`, `UserPromptSubmit`, or `SessionStart` | `hookSpecificOutput` with the messages as `additionalContext` |
| A message at any other event | The messages on standard error |

A correction and a warning are such other messages, and so is a failure, so none of them stops the action.

The adapter always exits 0, and whatever goes wrong inside it prints one line.
