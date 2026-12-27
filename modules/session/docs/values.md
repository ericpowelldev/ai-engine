# The values of a session

A session's values are named texts kept in a file of the session's own folder. The scripts `get` and `set` of the feature `values` read and write them, and any script or skill of a session can use them through those scripts. The engine's library has the form of the file and the name of the identifier's variable in `lib/sessions/values.py`, and the session's folder in `lib/sessions/folders.py`, so a module's code reads and writes the same values through the library.

## The session's folder

A session is known by its identifier, which is letters, digits, hyphens, and underscores, so that it is safe as a folder name. Its folder is in the profile's sessions folder, which the places file of the session's wired folder names, and is named `<unix start>-<identifier>`: the time the folder was made, in seconds, which is the session's start unless the folder was made later. The library finds a folder by the identifier. The action at the start of a session makes the folder, as does a write of the session that finds none. The folder also holds the files that other modules keep for the session, and `cleanup.md` says when it is removed.

## The session's origin

The action at every start of a session writes `origin.json` in the session's folder, one JSON object: `folder`, the folder the session started in, which a later start of the same session leaves as it is, and `transcript_path`, the file of its transcript, empty when the agent gives none. `features/values/session_origin.py` writes and reads it, and a missing or damaged file reads as none.

## The values file

The values are in `values.json` in the session's folder, one JSON object of names and texts:

```json
{
  "<name>": "<value>"
}
```

- A name is lower case letters, digits, hyphens, and underscores. A value is any text.
- When the file is read, an entry whose name or value is no text is passed over, and a missing file gives no values.
- A file that is there and cannot be read as one JSON object is damaged. It is never written over: a read and a `set` fail with a message that names it, and the file stays as it is.
- Each `set` reads the file, sets the one value, and writes the file whole, in name order, under the lock folder `values.lock` beside it, so that a session and its workers writing at once lose no value. A write that cannot take the lock within the library's wait fails, and a lock older than the library's stale time is broken. The wait and the stale time are the constants `VALUES_LOCK_WAIT_SECONDS` and `VALUES_STALE_LOCK_SECONDS` of `lib/sessions/values.py`.

## How a script finds the session

A command of a session has `ENGINE_SESSION_ID` only when the brand's action at the start of the session passed it on (`features/values/wiring/<brand>/README.md`). A script that works without the session's values, such as one run outside a session, finds no identifier and goes on without them.

## The values in the orientation report

The feature hands the part `values` of the orientation report, in the form `orientation_report_part` of the engine's library: a script part that runs `get`. The part holds every value of the session as `name: value` lines; with no value, the part is empty and the report leaves it out. The report is printed at every start, resume, clear, and compaction of a session, so the agent reads the values again after each.

## The notes of a session

The script `notes` keeps short notes in `notes.md` in the session's folder: what a wrap found and the architect has not confirmed, and what an idle wrap captured. The feature also hands the part `session notes` of the orientation report, which runs `notes show`: it prints the session's own open notes, or else those of the latest earlier session that has some and started in the same folder. They show at each start in that folder until `notes close` renames the file.
