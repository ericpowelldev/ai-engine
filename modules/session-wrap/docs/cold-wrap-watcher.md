# How the cold wrap's watcher works

The document `when-the-cold-wrap-wakes.md` states when the cold wrap wakes a session. This document gives the mechanism: the settings file that the wiring writes, the life of one watcher, and the state that the watchers of one session share.

## What the wiring needs and writes

The cold wrap is wired only when three things hold, and each one that fails is a wiring issue that names why no cold wrap is wired:

- the options `idle_seconds` and `give_up_seconds` are each a number above zero;
- a loaded module hands the place of a transcript reader for the brand being wired, as the README's *Forms handed and read* names;
- the brand's wiring finds a wake adapter for its agent, as the README's *Forms handed and read* names.

The shared wiring, `wiring/shared/watcher_settings.py`, writes the watcher's settings file, `<entry name>/cold-wrap.json` in the wired folder, where `<entry name>` is the module's entry name in the load order. Its keys are named in `utils/cold_wrap/cold_wrap_settings.py`:

| Key | What it holds |
|---|---|
| `idle_seconds` | The option, as the profile's settings resolve it |
| `give_up_seconds` | The option, as the profile's settings resolve it |
| `state_folder` | The profile's state folder, from the places of the wiring |
| `transcript_reader` | The absolute path of the transcript reader's file |

The watcher reads only this file, so it needs nothing else of the wiring. A file that is missing or not of its form ends the watcher quietly.

## One watcher

The brand's wiring makes the agent start a watcher at each prompt, through the wake adapter, with the watcher file of `wiring/<brand>/`, the wired folder, and the entry name. The watcher file reads the session's identifier and the path of its transcript from the agent's event and calls `watch_session` of `utils/cold_wrap/cold_wrap.py`, which:

1. Reads the settings file, and ends when it is unusable, when the session's identifier is not safe as a folder name, when there is no transcript path, or when the transcript reader cannot be loaded.
2. Becomes the session's newest watcher: it writes a fresh name of its own into the file `newest` of the session's cold wrap state. The watcher before it sees another name at its next look and ends.
3. Looks at the session until it is no longer the newest watcher or `give_up_seconds` have passed since its start. At each look it reads what the transcript gained since the saved place, folds it into the progress, saves the progress, and sleeps. The sleep is a tenth of `idle_seconds`, held between the bounds of `step_seconds` of the library's `lib/sessions/watching.py`, the upper bound being `STEP_SECONDS` of `cold_wrap.py`.
4. When the session is idle with unwrapped work, it records that work as named, saves the progress, and gives the wake message, which the wake adapter passes to the session. The message starts with `LABEL_START` of `cold_wrap.py`, says how long the session was idle, and names the procedure `cold-wrap`.

A transcript that cannot be read at one look changes nothing, and the watcher looks again at the next one.

## The state of a session

The state is in the folder `cold-wrap/` of the session's folder in the state folder, which is the folder named after the session's identifier.

- `newest` holds the name of the session's newest watcher.
- `progress.json` holds what the watchers of the session know, written whole at each look:

```json
{
  "cursor": <the saved place in the transcript, in the form of the library's transcript model>,
  "last_entry": <the time of the latest entry, in seconds>,
  "write_prompt": <the number of the latest prompt that wrote a file>,
  "wrap_prompt": <the number of the latest prompt that wrapped>,
  "named_prompt": <the number of the latest prompt whose work a wake named>
}
```

A prompt number of `-1` means none yet. A progress file that is missing or malformed reads as a fresh one, and a field of the wrong form reads as its fresh value.

The work is unwrapped when `write_prompt` is above both `wrap_prompt` and `named_prompt`. A prompt wraps when it uses a procedure whose name, with any namespace before a colon left out, is one of `WRAP_PROCEDURES` of `cold_wrap.py`. The cursor carries whether a tool call waits for its result, and while one waits the session is never idle.
