# worker-controls: the wiring for Claude

For Claude, a worker is a Claude Code subagent, and each limit is a Claude Code hook: a command that Claude Code runs at an event, with the event's JSON on standard input.

## Workers

Each worker is a definition file in the folder `agents/` of the wired folder, which Claude Code reads as its configuration folder. This folder sets the model and the reasoning effort of each tier for Claude, and writes those files in the write phase.

### The model and effort of each tier

`tier_models.py` holds the defaults of each tier in `DEFAULT_TIER_MODELS`: a `model`, given as a Claude Code model alias, and an `effort`. The group `claude` of the option `brand_tiers` is laid over them tier by tier, so a profile sets, for example, `brand_tiers.claude.lg.model` and keeps the rest of the defaults.

- `model` is a text with something in it, written as it stands into the subagent's `model` field, so it takes what Claude Code takes there.
- `effort` is one of `EFFORTS` of `tier_models.py`. An empty effort leaves the field out, so the worker runs at Claude Code's own default.
- A tier whose entry cannot be used gets no worker, with a wiring issue. A group that is no object keyed by tiers is a wiring issue and every tier keeps its default.

### The files it writes

`worker_definitions.py` writes, under `agents/` of the wired folder:

| File | Subagent name | Tools it may not use |
|---|---|---|
| `worker-<tier>.md`, one per tier that has a model and a usable entry of the option `tier_content_types` | `worker-<tier>` | none |
| `explore.md`, when the smallest tier has a model and a usable entry of the option `tier_content_types` | `Explore` | `EXPLORER_DISALLOWED_TOOLS`: the tools that write files |

Each file has the frontmatter `name`, `description`, `model`, `effort` (left out when empty), and `disallowedTools` (left out when no tool is listed), then the body: a short lead (`WORKER_LEAD` or `EXPLORER_LEAD`), then the text of each part for a worker that the tier carries, in the order handed. The description states the tier's purpose, from the module's shared wiring, so that the main agent picks a worker by it. The explorer carries the parts of the smallest tier and takes its model and effort.

The explorer takes the name `Explore`, so it replaces the explorer subagent that Claude Code has built in, and a session's searches run with the parts and the model of this module's smallest tier.

## Limits

### The hooks it hands

In the read phase, `limit_hooks.py` hands one value under the handoff `claude_settings`, in the form `{"settings": {"hooks": <hooks by event>}}`, which the wiring that writes Claude's settings file merges into that file. It hands nothing when the options cannot be used. Each hook is a `command` hook with the time limit `HOOK_TIMEOUT_SECONDS` of `limit_hooks.py`, and its command runs one of this module's scripts through the engine's entry script with the wired folder it is written into.

| Hook | Event | Matcher | Handed when |
|---|---|---|---|
| `guard` | `PreToolUse` | `LAUNCH_MATCHER`: the tools that start a subagent | `guard` is true |
| `turn-limit` | `PreToolUse` | none, so every tool | a transcript reader is handed for Claude and a tier has a turn limit above zero |
| `token-limit` | `PostToolUse` and `PostToolUseFailure` | none, so every tool | a transcript reader is handed for Claude |

The scripts of `module.json` have the path `wiring/{brand}/...`, so for Claude they are `guard.py`, `token_limit.py`, and `turn_limit.py` of this folder. The guard is the only rule that no worker starts a worker: a worker's definition lists no tool it may not use.

### Reading the event and answering

`hook_answer.py` is the frame of all three scripts. It loads the files of the module's `utils/limits/` by their paths, reads the event's JSON, and takes from it `session_id`, `agent_id`, `agent_type`, and `transcript_path`. Claude Code sets `agent_id` only on a call that a subagent makes, so a call without it is the main agent's and every limit lets it pass. `agent_type` is the subagent's name, whose last part after a hyphen gives its tier. `transcript_path` is the main session's transcript, from which the transcript reader finds the subagent's own.

- **A block** prints its words on standard error and exits with `BLOCK_EXIT_CODE` of `hook_answer.py`, which Claude Code reads as a block of the tool call, and shows the words to the subagent.
- **A note** prints a JSON object on standard output, `hookSpecificOutput` with the event's `hookEventName` and the note as `additionalContext`, and exits 0, so Claude Code adds the note beside the tool's result.
- **Anything else,** a crash or input that cannot be read included, exits 0 with no output, so the call goes on.

## Claude Code features used

- Subagents defined as Markdown files with YAML frontmatter in the folder `agents/` of the configuration folder, with a transcript of their own beside the session's.
- The frontmatter fields `name`, `description`, `model`, `effort`, and `disallowedTools`.
- The built-in subagent `Explore`, which a definition of the same name replaces.
- Hooks in the settings file, of type `command`, with a matcher for the tools that start a subagent.
- The events `PreToolUse`, `PostToolUse`, and `PostToolUseFailure`, with the input fields `session_id`, `agent_id`, `agent_type`, `transcript_path`, and `hook_event_name`.
- Exit code 2 of a `PreToolUse` hook, which blocks the tool call.
- `additionalContext` of a hook's JSON output, which reaches the agent.
