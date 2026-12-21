# When the cold wrap wakes a session

Each prompt of a session starts a watcher, and the watcher before it ends at its next look, so a new prompt ends the wait.

- The session is idle when its latest entry is older than the idle time, counted from no earlier than the watcher's start, and no tool call waits for its result.
- The session has unwrapped work when it wrote a file in a prompt after the prompt of its last wrap. A prompt counts as a wrap when it uses the procedure `wrap` or `cold-wrap`, and the files written in that same prompt belong to the wrap. A file written by a shell command is not seen.
- The session is woken once for the same work. After a wake, only a file written in a later prompt makes the session due again.
- The watcher reads the session's transcript from where its last read stopped, through the transcript reader handed for the brand. It ends quietly at the give-up time, and anything unexpected ends it quietly.

Its state is in the folder `cold-wrap/` of the session's folder in the state folder: the newest watcher's name, and the progress file with the saved place in the transcript, the time of the latest entry, and the prompts of the latest write, the latest wrap, and the work already named.
