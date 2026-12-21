# When the cold wrap wakes a session

Each prompt of a session starts a watcher, and the watcher before it ends at its next look, so a new prompt ends the wait.

- The session is idle when its latest entry is older than the idle time, counted from no earlier than the watcher's start, and no tool call waits for its result.
- The session has unwrapped work when it wrote a file in a prompt after the prompt of its last wrap. A prompt counts as a wrap when it uses one of the procedures of `WRAP_PROCEDURES` of `utils/cold_wrap/cold_wrap.py`, and the files written in that same prompt belong to the wrap. A file written by a shell command is not seen.
- The session is woken once for the same work. After a wake, only a file written in a later prompt makes the session due again.
- The watcher reads the session's transcript from where its last read stopped, through the transcript reader handed for the brand. It ends quietly at the give-up time, and anything unexpected ends it quietly.
