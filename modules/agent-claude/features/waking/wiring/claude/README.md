# Waking an idle session of Claude

The module hands `claude_wake`, from which another module's wiring builds a hook that runs a watcher in the background (`lib/docs/watchers.md`):

```json
{"command": "<the line that starts the script wake>", "handler": {"type": "command", "asyncRewake": true}}
```

The hook's command is `command`, then the watcher file's path, the wired folder's path, and the module key of the watcher's module, each quoted for a shell. Its `timeout` is above the watcher's longest run, since Claude stops the hook then.

`wake.py` runs the watcher on the hook's input. A message goes to standard error with exit code 2, which wakes the session. Every other case exits 0, also a broken watcher.

In a print-mode run (`claude -p`), `wake.py` starts no watcher, because Claude waits for such a hook before its first turn.
