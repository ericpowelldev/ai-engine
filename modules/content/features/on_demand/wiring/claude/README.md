# The wiring of loading on demand for Claude

For Claude, loading on demand runs through Claude Code's hooks: commands that Claude Code runs at its events, with the event's JSON on standard input. This folder hands those hooks and holds the scripts that the hooks run.

## The hooks it hands

In the hand phase, `loading_hooks.py` hands one value under the handoff `claude_settings`, in the form `{"settings": {"hooks": <hooks by event>}}`, which the wiring that writes Claude's settings file merges into that file. It hands nothing when every option below is off. Each hook is a `command` hook with the time limit `HOOK_TIMEOUT_SECONDS` of `loading_hooks.py`, and its command runs one of the module's scripts through the engine's entry script, `engine.py run --wired <wired folder> <module path> <script> [arguments...]`, so that it works in a session that no launcher started. The command is built with `event_run_line` of `lib/runs/runs.py`, so when the engine's folder has moved, the guard lets the write through, and no other hook stops its event.

| Event | Matcher | Script | Turned on by |
|---|---|---|---|
| `UserPromptSubmit` | none | `prompt-line`, with the file of the line | `on_demand.prompt_line` |
| `SessionStart` | none | `session-start`, with the sessions folder and `loaded_log_keep_days` | `on_demand.loaded_log` |
| `PostToolUse` | `Skill` | `loaded-log`, with the sessions folder | `on_demand.loaded_log` |
| `UserPromptExpansion` | none | `loaded-log`, with the sessions folder | `on_demand.loaded_log` |
| `PreToolUse` | `Write\|Edit\|MultiEdit\|NotebookEdit` | `guard`, with the sessions folder and the guard file | `on_demand.guard` |

What `prompt-line` prints at `UserPromptSubmit` is added to the prompt as context.

## The scripts of this folder

The scripts `loaded-log`, `guard`, and `session-start` of `module.json` have the path `features/on_demand/wiring/{brand}/...`, so for Claude they are the files of this folder. `event_input.py` reads the hook's JSON and the fields that they use.

- **`loaded_log_hook.py`:** after the tool `Skill`, the name is the skill of the tool's input (`tool_input.skill`); when a prompt expands a slash command, it is the event's `command_name`. The name is added to the loaded log of the event's `session_id`.
- **`guard.py`:** the written file is the tool input's `file_path`, else its `notebook_path`. Its path is taken relative to the folder in `CLAUDE_PROJECT_DIR`, else the event's `cwd`. For a stopped write it prints a JSON object, `hookSpecificOutput` with `permissionDecision` as `deny` and the line as `permissionDecisionReason`, which Claude Code shows the agent. Every other outcome prints nothing, and the exit code is always 0.
- **`session_start.py`:** the event's `source` says how the session started: at `clear` or `compact`, the session's own log is removed; at `startup`, every old log is removed; at `resume`, nothing.

A call from a subagent carries an `agent_id` in its input, and both the loaded log and the guard leave it alone.

## Claude Code features used

- Hooks in the settings file, of type `command`, with a matcher for the tool events.
- The events `UserPromptSubmit`, `SessionStart`, `PostToolUse`, `PreToolUse`, and `UserPromptExpansion`, with the input fields `session_id`, `cwd`, `source`, `tool_input`, `command_name`, and `agent_id`.
- `permissionDecision` and `permissionDecisionReason` of a `PreToolUse` hook's JSON output, which deny the tool call.
- The variable `CLAUDE_PROJECT_DIR`, which Claude Code sets for a hook.
- Skills and slash commands as what a session loads.
