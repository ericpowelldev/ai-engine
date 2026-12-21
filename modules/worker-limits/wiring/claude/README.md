# worker-limits: the wiring for Claude

For Claude, a worker is a Claude Code subagent, and each limit is a Claude Code hook: a command that Claude Code runs at an event, with the event's JSON on standard input. This folder hands those hooks and holds the scripts that they run.

## The hooks it hands

In the read phase, `limit_hooks.py` hands one value under the handoff `claude_settings`, in the form `{"settings": {"hooks": <hooks by event>}}`, which the wiring that writes Claude's settings file merges into that file. It hands nothing when the options cannot be used. Each hook is a `command` hook with the time limit `HOOK_TIMEOUT_SECONDS` of `limit_hooks.py`, and its command runs one of this module's scripts through the engine's entry script with the wired folder it is written into.

| Hook | Event | Matcher | Handed when |
|---|---|---|---|
| `guard` | `PreToolUse` | `LAUNCH_MATCHER`: the tools that start a subagent | `guard` is true |
| `turn-limit <wired folder>` | `PreToolUse` | none, so every tool | a transcript reader is handed for Claude and a tier has a turn limit above zero |
| `token-limit <wired folder>` | `PostToolUse` and `PostToolUseFailure` | none, so every tool | a transcript reader is handed for Claude |

The scripts of `module.json` have the path `wiring/{brand}/...`, so for Claude they are `guard.py`, `token_limit.py`, and `turn_limit.py` of this folder.

## Reading the event and answering

`hook_answer.py` is the frame of all three scripts. It puts the module's `utils/limits/` on the import path, reads the event's JSON, and takes from it `session_id`, `agent_id`, `agent_type`, and `transcript_path`. Claude Code sets `agent_id` only on a call that a subagent makes, so a call without it is the main agent's and every limit lets it pass. `agent_type` is the subagent's name, whose last part after a hyphen gives its tier. `transcript_path` is the main session's transcript, from which the transcript reader finds the subagent's own.

- **A block** prints its words on standard error and exits with `BLOCK_EXIT_CODE` of `hook_answer.py`, which Claude Code reads as a block of the tool call, and shows the words to the subagent.
- **A note** prints a JSON object on standard output, `hookSpecificOutput` with the event's `hookEventName` and the note as `additionalContext`, and exits 0, so Claude Code adds the note beside the tool's result.
- **Anything else,** a crash or input that cannot be read included, exits 0 with no output, so the call goes on.

## Claude Code features used

- Hooks in the settings file, of type `command`, with a matcher for the tools that start a subagent.
- The events `PreToolUse`, `PostToolUse`, and `PostToolUseFailure`, with the input fields `session_id`, `agent_id`, `agent_type`, `transcript_path`, and `hook_event_name`.
- Exit code 2 of a `PreToolUse` hook, which blocks the tool call.
- `additionalContext` of a hook's JSON output, which reaches the agent.
- Subagents, with a transcript of their own beside the session's.
