# The hang check

A watcher wakes the session when one of its workers or one of its background tasks has hung, so that the agent looks at it in place of waiting for ever. It needs a transcript reader and the wake adapter of the brand, and without either the wiring reports an issue and wires no hang check.

## What counts as hung

Every wait below is the option `hang_check.hang_seconds`, counted from no earlier than the watcher's start or the machine's last wake.

- A worker that has started and not stopped, and whose transcript has had nothing new for the wait. A worker whose transcript shows a call that starts another worker, still waiting for its result, is not hung, since it waits on that worker.
- A background task that the session's latest list of running tasks still shows, and to whose output file nothing was written for the wait. When the file's first line ends with the path of an existing file, a write to that file counts too, since a command can send its output elsewhere and print only where. A task whose output file is not known, or is not there, has hung once it has been listed for the wait. A task that a later list leaves out has ended. Every kind of work that runs in the background is one, such as a shell command or a monitor, except a worker, which has its own record.

A new process of the session runs none of the old workers and tasks, so the watcher forgets them.

## The message

The message names each hang: a worker by its identifier and what it was doing, a background task by its identifier, its command cut to one line, and how long it has written nothing, or how long it has run when its output file is not known. It asks the agent to check each one, stop it or restart its work unless it is meant to run long, and tell the architect in a line or two what hung and what it did. Each hang is named once, and again only when it is still there after `repeat_seconds`. A task that is judged by its output also has to have written something after it was named, so a server that stays silent is named once.

## The watcher

One watcher runs per session.

### The settings file

What every watcher shares is in `lib/docs/watchers.md`. The settings file is `hang-check.json` in the module's folder of the wired folder. Its keys are `hang_seconds`, `repeat_seconds`, and `give_up_seconds`, the options of the group `hang_check`, named in `features/hang_check/hang_settings.py`, and those that every watcher has.

### The neutral event

A brand's watcher file turns each event of its agent into a `SessionEvent` of `features/hang_check/hang_check.py` and calls `watch_session` with it:

| Field | What it tells |
|---|---|
| `session_id` | The session |
| `transcript` | The path of the session's transcript, which names the output files of its background tasks, and from which the reader finds each worker's transcript |
| `new_process` | A new process of the session began, so the workers and tasks of the old one are forgotten |
| `worker_started` | The identifier of a worker that started, or empty |
| `worker_stopped` | The identifier of a worker that stopped, or empty |
| `running_tasks` | The background tasks that the event lists as running, each identifier with the task's command, or none when the event has no list |

### One call

Each call reads the settings file, and ends when it is unusable, when the session's identifier is not safe as a folder name, when the session's folder cannot be had, or when there is no transcript path. It then stores what the event tells in the session's state, before anything else, so that no event is lost. It ends there when the transcript reader cannot be loaded, or when a live watcher already watches the session: one whose beat is no older than `BEAT_STEPS` steps. Otherwise it becomes the session's newest watcher (`lib/docs/watchers.md`).

### The looks

The watcher looks at the session until it is no longer the newest watcher or `give_up_seconds` have passed since its start. The sleep between two looks is a tenth of `hang_seconds`, the upper bound being `STEP_SECONDS` of `hang_check.py`. At each look it:

1. Takes the machine to have slept when the look comes more than `LATE_SECONDS` past its step, and counts every wait again from now.
2. Writes its beat.
3. Reads each worker that started and has not stopped, and started less than `give_up_seconds` ago. A transcript is read again only when the file's last write changed, from the saved place, through the reader's `worker_transcript` and `read_increment`. The read records the time of the latest entry, the calls that start another worker, and the output file of each background task that the transcript names.
4. Looks for the output file of each running task that has none yet: in what the session's own transcript gained, then in the transcripts of its workers, the stopped ones too. With none missing, it reads neither.
5. Gives the hangs of the workers and the running tasks, and selects those that are due by `is_due` of `features/hang_check/task_hangs.py`, which also judges each task. With any due, it notes them as named and gives the wake message, which the wake adapter passes to the session.
6. Ends quietly when nothing has been in flight, no open worker and no running task, for `IDLE_EXIT_SECONDS`.

A worker's hang says what it was in the middle of: the tools of the calls that wait for their result, else a model call. When the watcher ends, it clears its beat while it is still the newest watcher, so the next event starts a new watcher at once. Anything unexpected ends a watcher quietly. The constants named here are those of `hang_check.py`, and those of a task's first line and command are in `task_hangs.py`.

### The state of a session

The state is in the folder `hang-check/` of the session's folder in the sessions folder. `lib/sessions/folders.py` names and finds that folder, and a call makes it when there is none. Every file is a JSON object written whole in one step, and a file that cannot be read reads as empty.

| File | What is in it | Written by |
|---|---|---|
| `newest` | The name of the session's newest watcher, as text | A call that becomes the watcher |
| `beat.json` | `{"at": <time>}`, the watcher's last look | The watcher |
| `said.json` | Each hang's key with the time it was last named. A worker's key is its identifier, a task's is `task-<identifier>` | The watcher |
| `tasks.json` | `{"at": <time>, "running": {<identifier>: <time first listed>}, "commands": {<identifier>: <command>}}`, from the latest list | Each event with a list, and a new process, which empties it |
| `workers/<identifier>.json` | `{"started": <time>, "stopped": <time or null>}` | Only that worker's start and stop. A new process removes them all |

A worker whose identifier is not safe as a file name gets no record.
