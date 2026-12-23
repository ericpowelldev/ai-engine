# Watchers

A watcher is a Python file of a module with `watch(event, wired_folder, module_key, clock)`, which gives a message or nothing. A module's wiring makes the brand's agent run it in the background at an event, through the brand's wake adapter, which passes the message to the session and wakes it. `lib/sessions/watchers.py` runs a watcher and wires one. `run_watcher` loads the file with the function it is given, `load_file`, which loads it inside its module's package, so that its relative imports work; a wake adapter hands it `import_module_file` of the baseline. This document states what every watcher shares; a module's own document states what differs.

## What the wiring needs

A watcher is wired only when each of these holds. Each one that fails is a wiring issue that names why the watcher is not wired.

- A loaded module hands the place of a transcript reader for the brand being wired (`lib/forms/transcript_reader.py`).
- The brand's wiring finds a wake adapter for its agent: the last handed value that holds a text `command` and an object `handler`.

Each option the watcher uses is a number above zero. A value of the wrong form takes its default, with a wiring issue.

## The settings file

The wiring writes `<file>` in the module's folder of the wired folder, through `write_watcher_settings`. It holds the options as the profile's settings resolve them, and two keys that every watcher has:

| Key | What it holds |
|---|---|
| `sessions_folder` | The folder of the profile's session folders |
| `transcript_reader` | The absolute path of the transcript reader's file |

The watcher reads only this file. A file that is missing or not of its form ends the watcher quietly.

## The newest watcher

An event starts a watcher for its session. It first reads the settings file, and ends when the file is unusable, when the session's identifier is not safe as a folder name, when there is no transcript path, or when the transcript reader cannot be loaded. It then becomes the session's newest watcher by writing a fresh name of its own into the file `newest` in the session's folder (`folders.md`, *Session folders*). A watcher before it sees another name at its next look and ends. A watcher also ends when its `give_up_seconds` have passed since its start.

## The step

The sleep between two looks is a tenth of the module's waiting option, held between the bounds that `step_seconds` of `lib/sessions/watching.py` takes, the upper bound being the module's own. Anything unexpected ends a watcher quietly, so a broken watcher never disturbs a session.

## The entry for the agent's event

`watcher_handler` builds the entry from the wake adapter that the brand handed, with these changes:

- `command` is the handed `command`, then the watcher file, the wired folder, and the module's key, each quoted for a shell.
- `timeout` is `give_up_seconds` rounded up, plus `TIMEOUT_MARGIN_SECONDS`. The agent stops a background run at its timeout, and the watcher ends on its own before then.

The brand's wiring hands the entry to the brand's settings under its action at an event.
