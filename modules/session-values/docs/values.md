# The values of a session

A session's values are named texts kept in a file of the session's own folder. The scripts `get` and `set` of this module read and write them, and any script or procedure of a session can use them through those scripts. The form of the file, the session's folder, and the name of the identifier's variable are the engine's library's, in `lib/sessions/values.py`, so a module's code reads and writes the same values through the library.

## The session's folder

A session is known by its identifier, which is letters, digits, hyphens, and underscores, so that it is safe as a folder name. Its folder is the folder named after the identifier in the profile's state folder, which the places file of the session's wired folder names. The action at the start of a session makes the folder, and the folder also holds the files that other modules keep for the session.

## The values file

The values are in `values.json` in the session's folder, one JSON object of names and texts:

```json
{
  "<name>": "<value>"
}
```

- A name is lower case letters, digits, hyphens, and underscores. A value is any text.
- When the file is read, an entry whose name or value is no text is passed over, and a file that is missing or cannot be read gives no values.
- Each `set` reads the file, sets the one value, and writes the file whole, in name order, under the lock folder `values.lock` beside it, so that a session and its workers writing at once lose no value. A write that cannot take the lock within the library's wait fails, and a lock older than the library's stale time is broken. The wait and the stale time are the constants `VALUES_LOCK_WAIT_SECONDS` and `VALUES_STALE_LOCK_SECONDS` of `lib/sessions/values.py`.

## How a script finds the session

`get` and `set` find the state folder through the places file of the session's wired folder, which the variable of the wired folder names, and the session through `--session`, else the variable `ENGINE_SESSION_ID`. Each gives a message and the exit code `USAGE_EXIT_CODE` of `baseline/scripts/script_output.py` when there is no wired folder or usable places file, no session, an identifier that is not valid, or a name that is not valid. `set` gives the exit code `FAILURE_EXIT_CODE` of the same file when the value cannot be written.

A command of a session has `ENGINE_SESSION_ID` only when the brand's action at the start of the session passed it on (`wiring/<brand>/README.md`). A script that works without the session's values, such as one run outside a session, finds no identifier and goes on without them.

## The values in the orientation report

The module hands the part `values` of the orientation report, in the form `orientation_report_part` of the engine's library: a script part that runs `get`. The part holds every value of the session as `name: value` lines; with no value, the part is empty and the report leaves it out. The report is printed at every start, resume, clear, and compaction of a session, so the agent reads the values again after each.
