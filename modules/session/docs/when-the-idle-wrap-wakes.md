# When the idle wrap wakes a session

Each prompt of a session starts a watcher, and the watcher before it ends at its next look, so a new prompt ends the wait.

- The session is idle when its latest entry is older than the idle time, counted from no earlier than the watcher's start, and no tool call waits for its result.
- The session has unwrapped work when it wrote a file in a prompt after the prompt of its last wrap. A prompt counts as a wrap when it uses one of the skills of `WRAP_SKILLS` of `features/idle_wrap/idle_wrap.py`, and the files written in that same prompt belong to the wrap. A file written by a shell command is not seen.
- The session is woken once for the same work. After a wake, only a file written in a later prompt makes the session due again.
- A session that has been idle for longer than the idle time and `LATE_SECONDS` of `features/idle_wrap/idle_wrap.py` is not woken, and its watcher ends: the machine slept, and the agent's cache is gone. The work stays unwrapped, so the watcher of the next prompt can name it.
- A watcher that reaches the option `idle_wrap.give_up_seconds` ends without a word.
