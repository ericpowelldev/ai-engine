# The limits for Claude

Each limit is a Claude Code hook: a command that Claude Code runs at an event, with the event's JSON on standard input.

## The hooks it hands

In the read phase, `limit_hooks.py` hands one value under the handoff `claude_settings`, in the form `{"settings": {"hooks": <hooks by event>}}`, which the wiring that writes Claude's settings file merges into that file. Each hook is a `command` hook with the time limit `HOOK_TIMEOUT_SECONDS`, and its command runs one of this module's scripts through the engine's entry script with the wired folder it is written into.

| Script | File | Events | Matcher | Handed when |
|---|---|---|---|---|
| `guard` | `guard.py` | `PreToolUse` | `LAUNCH_MATCHER`: the tools that start a subagent | the option `limits.guard` is true |
| `limits`, for the turn limit | `limits_hook.py` | `PreToolUse` | none, so every tool | a transcript reader is handed for Claude, and a tier has a turn limit |
| `limits`, for the soft token limit | `limits_hook.py` | `PostToolUse` and `PostToolUseFailure` | none, so every tool | a transcript reader is handed for Claude |

The script `limits` takes the limit from the event's `hook_event_name`: the turn limit before the call, and the soft token limit after it.

The guard is the only rule that no worker starts a worker: a worker's definition lists no tool it may not use.

## Reading the event and answering

`hook_answer.py` is the frame of both scripts. It reads the event's JSON and takes from it `session_id`, `agent_id`, `agent_type`, and `transcript_path`. Claude Code sets `agent_id` only on a call that a subagent makes, so a call without it is the main agent's and every limit lets it pass. `agent_type` is the subagent's name, whose last part after a hyphen gives its tier. The explorer, `Explore`, names none. While the wired folder has the definition that the feature `tiers` writes for it, it counts as the worker of its tier (`worker_names.py` of that feature), and otherwise it is the one that Claude Code has built in, which counts as the largest tier. `transcript_path` is the main session's transcript, from which the transcript reader finds the subagent's own.

- **A block** prints a JSON object on standard output, `hookSpecificOutput` with `permissionDecision` as `deny` and the words as `permissionDecisionReason`, and exits 0. Claude Code then refuses the tool call and shows the words to the subagent.
- **A note** prints a JSON object on standard output, `hookSpecificOutput` with the event's `hookEventName` and the note as `additionalContext`, and exits 0, so Claude Code adds the note beside the tool's result.
- **Anything else,** a crash or input that cannot be read included, exits 0 with no output, so the call goes on. When the engine's folder has moved, the call goes through too: each command is built with `event_run_line` of `lib/runs/runs.py`.

## Claude Code features used

- Hooks in the settings file, of type `command`, with a matcher for the tools that start a subagent.
- The events `PreToolUse`, `PostToolUse`, and `PostToolUseFailure`, with the input fields `session_id`, `agent_id`, `agent_type`, `transcript_path`, and `hook_event_name`.
- `permissionDecision` and `permissionDecisionReason` of a `PreToolUse` hook's JSON output, which deny the tool call.
- `additionalContext` of a hook's JSON output, which reaches the agent.
