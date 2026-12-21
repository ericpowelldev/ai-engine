# How the hang check's watcher works

The documents `what-counts-as-hung.md` and `message.md` state what counts as hung and the message, and the README states the options. This document gives the mechanism: what the wiring needs and writes, the neutral event, the life of one watcher, how it takes the session and looks at it, and the files of a session's state. One watcher runs per session.

## What the wiring needs and writes

The hang check is wired only when three things hold, and each one that fails is a wiring issue that names why no hang check is wired:

- the options `hang_seconds`, `repeat_seconds`, and `give_up_seconds` are each a number above zero;
- a loaded module hands the place of a transcript reader for the brand being wired, as the README's *Forms handed and read* names;
- the brand's wiring finds a wake adapter for its agent, as the README's *Forms handed and read* names.

The shared wiring, `wiring/shared/watcher_settings.py`, writes the watcher's settings file, `<entry name>/hang-check.json` in the wired folder, where `<entry name>` is the module's entry name in the load order. Its keys are named in `utils/hang/hang_settings.py`: the three options as the profile's settings resolve them, `state_folder` (the profile's state folder), and `transcript_reader` (the absolute path of the reader's file). The watcher reads only this file, and a file that is missing or not of its form ends the watcher quietly.

## The neutral event

A brand's watcher file turns each event of its agent into a `SessionEvent` of `utils/hang/hang_check.py` and calls `watch_session` with it:

| Field | What it tells |
|---|---|
| `session_id` | The session |
| `transcript` | The path of the session's transcript, from which the reader finds each worker's transcript |
| `new_process` | A new process of the session began, so the workers and commands of the old one are forgotten |
| `worker_started` | The identifier of a worker that started, or empty |
| `worker_stopped` | The identifier of a worker that stopped, or empty |
| `running_commands` | The identifiers of the background commands that the event lists as running, or none when the event has no list |

## One call

Each call reads the settings file, and ends when it is unusable, when the session's identifier is not safe as a folder name, or when there is no transcript path. It then keeps what the event tells in the session's state, before anything else, so that no event is lost. It ends there when the transcript reader cannot be loaded, or when a live watcher already watches the session: one whose beat is no older than `BEAT_STEPS` steps. Otherwise it becomes the session's newest watcher, by writing a fresh name of its own into the file `newest`, which ends any watcher before it at its next look.

## The looks

The watcher looks at the session until it is no longer the newest watcher or `give_up_seconds` have passed since its start. The sleep between two looks is a tenth of `hang_seconds`, held between the bounds of `step_seconds` of the library's `lib/sessions/watching.py`, the upper bound being `STEP_SECONDS` of `hang_check.py`. At each look it:

1. Takes the machine to have slept when the look comes more than `LATE_SECONDS` past its step, and counts every wait again from now.
2. Writes its beat.
3. Reads each worker that started and has not stopped, and started less than `give_up_seconds` ago. A worker's transcript is read again only when the file's last write changed, from the saved place, through the reader's `worker_transcript` and `read_increment`. The read keeps the time of the worker's latest entry and the calls in it that start another worker.
4. Gives the hangs of the workers and the running commands, and keeps those that are due: not named before, or named at least `repeat_seconds` ago. With any due, it notes them as named and gives the wake message, which the wake adapter passes to the session.
5. Ends quietly when nothing has been in flight, no open worker and no running command, for `IDLE_EXIT_SECONDS`.

A worker's hang says what it was in the middle of: the tools of the calls that wait for their result, else a model call. When the watcher ends, it clears its beat while it is still the newest watcher, so the next event starts a new watcher at once. Anything unexpected ends a watcher quietly. The constants named here are those of `hang_check.py`.

## The state of a session

The state is in the folder `hang-check/` of the session's folder in the state folder, which is the folder named after the session's identifier. Every file is a JSON object written whole in one step, and a file that cannot be read reads as empty.

| File | What it holds | Written by |
|---|---|---|
| `newest` | The name of the session's newest watcher, as text | A call that becomes the watcher |
| `beat.json` | `{"at": <time>}`, the watcher's last look | The watcher |
| `said.json` | Each hang's key with the time it was last named. A worker's key is its identifier, a command's is `command-<identifier>` | The watcher |
| `commands.json` | `{"at": <time>, "running": {<identifier>: <time first listed>}}`, from the latest list | Each event with a list, and a new process, which empties it |
| `workers/<identifier>.json` | `{"started": <time>, "stopped": <time or null>}` | Only that worker's start and stop. A new process removes them all |

A worker whose identifier is not safe as a file name gets no record.
