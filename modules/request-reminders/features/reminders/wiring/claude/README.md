# The wiring of request reminders for Claude

For Claude, the note of the reminders reaches the agent through a hook of Claude Code: a command that Claude Code runs when a prompt is submitted, with the event's JSON on standard input. What the command returns as `additionalContext` reaches the agent beside the prompt, with no entry in the chat.

## The hook it hands

In the hand phase, `reminder_hook.py` hands one value under the handoff `claude_settings`, in the form `{"settings": {"hooks": <hooks by event>}}`, which the wiring that writes Claude's settings file merges into that file. It hands one `command` hook at `UserPromptSubmit`, with the time limit `HOOK_TIMEOUT_SECONDS` of `reminder_hook.py`, and only when a reminder is for the main session. The command runs the script `remind` of `module.json` on the file `reminders.txt` of the wired folder, through the engine's entry script. It is built with `event_run_line` of `lib/runs/runs.py`, so it stops no prompt when the engine's folder has moved.

## The script

`remind.py` prints the text of `reminders.txt` as `additionalContext`, and always exits 0. It prints nothing in these cases:

- **An automatic turn:** the event also fires for turns that nobody typed, and its input has no field that marks them. They are told apart by how the prompt starts, with one of `AUTOMATIC_TURN_MARKS` of `remind.py`: the tag of a background task's notice, the tag of a message from a worker or from another session, or the line that opens such a message in a transcript.
- **A command alone:** a `/` and one word, with nothing after it. A command with text after it gets the note.
- **A worker's call:** its input has an `agent_id`.
- **Nothing to say:** the input is no JSON object or has no prompt, or the file is missing or empty.

A prompt that the architect set up to run later, such as one of `/loop` or of a scheduled run, gets the note.

## Claude Code features used

- Hooks in the settings file, of type `command`.
- The event `UserPromptSubmit`, with the input fields `prompt` and `agent_id`.
- `additionalContext` of the hook's JSON output.
