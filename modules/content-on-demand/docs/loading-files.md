# The files of loading on demand

Loading on demand works through three files: two that a wiring writes into the wired folder, and one per session that the scripts write while the session runs. The scripts read only these files, so a session's checks never wire again and never read the module's options.

## In the wired folder

Both files sit under the folder named after the module's entry name in the load order. `wiring/shared/loading_files.py` names their paths (`prompt_line_path` and `pieces_path`), and the brand's wiring passes each script the full path of its file.

- **The line added to each prompt:** a text file that holds `prompt_line_text`, trimmed, with one line end. It is written while `prompt_line` is on. It is read by the script `prompt-line`, never loaded as content, so the wiring measures no load for it.
- **The pieces file:** written while `guard` is on, a JSON object whose key `pieces` maps each piece's name to its list of file patterns:

```json
{
  "pieces": {
    "<piece name>": ["<file pattern>", "<file pattern>"]
  }
}
```

It lists each piece loaded on demand that has file patterns, from the pieces that the baseline collects in the write phase. A name that several pieces share appears once, with the patterns of the first. `utils/loading/pieces.py` renders and reads the file; an entry whose patterns are no list of texts is left out when it is read, and a file that is missing or in another form reads as no pieces, so every write passes.

## The guard's check

Before a file write, the guard takes the written file's path relative to the project's folder, which the brand's event gives, and matches it against each piece's patterns. A path outside that folder is matched without its leading slashes. A leading `/private` is left out of both sides, so the two names that macOS gives one folder compare alike, and on macOS the comparison ignores case (`PATHS_IGNORE_CASE` of `utils/loading/pieces.py`). Each piece with a matching pattern that the session's loaded log lacks is named, in the pieces file's order, in the line that stops the write.

## The loaded log

Each session has its own loaded log, `loaded-log.json` in the session's folder, which is the folder named after the session's identifier in the profile's state folder. An identifier that is not safe as a folder name has no folder, and nothing is logged for it. The log is a JSON object, `{"loaded": [<names>]}`, each name once, in the order loaded. A name keeps only letters, digits, colons, hyphens, and underscores.

- **Adding a name:** a call takes the lock folder `loaded-log.lock` beside the log, reads the log, adds the name when it is new, writes the log whole through a temporary file, and removes the lock. A call that cannot take the lock within `LOCK_WAIT_SECONDS` adds nothing, and a lock older than `STALE_LOCK_SECONDS` is broken. Both constants are in `utils/loading/loaded_log.py`.
- **Clearing:** at a clear or a compaction, the session's own log and its lock are removed, since the loaded pieces have left the context. At a new session's start, every session's log last changed more than `loaded_log_keep_days` days ago is removed.
- **Reading:** a log that is missing or in another form reads as no names, so the guard stops each write that a piece governs until that piece is loaded.
