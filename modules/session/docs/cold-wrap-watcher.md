# How the cold wrap's watcher works

What every watcher shares is in `lib/docs/watchers.md`, and `when-the-cold-wrap-wakes.md` states when this one wakes a session.

## The settings file

The settings file is `cold-wrap.json` in the module's folder of the wired folder. Its keys are `idle_seconds` and `give_up_seconds`, the options of the group `cold_wrap`, named in `features/cold_wrap/cold_wrap_settings.py`, and those that every watcher has.

## One watcher

The brand's wiring makes the agent start a watcher at each prompt, through the wake adapter, with the watcher file of `features/cold_wrap/wiring/<brand>/`, the wired folder, and the module's key. The watcher file reads the session's identifier and the path of its transcript from the agent's event and calls `watch_session` of `features/cold_wrap/cold_wrap.py`, which:

1. Reads the settings file and becomes the session's newest watcher, or ends, as every watcher does.
2. Looks at the session until it is no longer the newest watcher or `give_up_seconds` have passed since its start. At each look it reads what the transcript gained since the saved place, folds it into the progress, saves the progress, and sleeps. The sleep is a tenth of `idle_seconds`, the upper bound being `STEP_SECONDS` of `cold_wrap.py`.
3. When the session is idle with unwrapped work, it records that work as named, saves the progress, and gives the wake message, which the wake adapter passes to the session. The message starts with `LABEL_START` of `cold_wrap.py`, says how long the session was idle, and names the skill `cold-wrap`.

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

The work is unwrapped when `write_prompt` is above both `wrap_prompt` and `named_prompt`. A prompt wraps when it uses a skill whose name, with any namespace before a colon left out, is one of `WRAP_SKILLS` of `cold_wrap.py`. The cursor carries whether a tool call waits for its result, and while one waits the session is never idle.
