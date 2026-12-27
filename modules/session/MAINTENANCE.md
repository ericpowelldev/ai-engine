# Maintaining session

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says. `__tests__/` and `__fixtures__/` mirror the module's folders.

- A test of a brand's wiring wires a temporary profile that loads this module and that brand's agent module, in a temporary engine root and a temporary home, and runs each action as the agent runs it.
- The fixture module `skill-handler` handles the skills where a test needs them written.
- The test of the wiring of `compaction` also runs the written command in a shell, so it needs one that `find_bash` of the library finds.
- The test of `cleanup` passes its own time to the removal and sets the times of its files.
- The idle wrap's watcher runs in the test's process with a fake clock over fixture transcripts that a small fixture reader of the neutral model reads.
- The test of the shared connectors of `wrap` checks the piece of the always-on text and the part for a worker that name the folder for temporary files.

## Generated files

- `report-parts.json` in the module's folder of the wired folder, written by the shared wiring of `orientation`. Its form belongs to `features/orientation/parts_file.py`.
- `idle-wrap.json` in the module's folder of the wired folder, written by the brand's wiring of `idle_wrap`, which the watcher reads.
- `wrap.json` in the module's folder of the wired folder, written by the shared wiring of `wrap`. Its form belongs to `features/wrap/wrap_settings.py`.
- In the session's folder of the sessions folder: the values, the origin, the notes of the script `notes`, the watcher's state, and the file `used` of `cleanup`.

## Forms that others rely on

- The variable `ENGINE_SESSION_ID`, set at the start of a session, and the session's folder in the sessions folder. Their reading and writing belong to the library's `sessions` folder.
- The variables that a script part finds in its environment: the session's wired folder, brand, and identifier.
- The names and the amendable parts of the skills, which other modules amend.
- The handed forms of `docs/forms.md`.
- `cleanup` removes a whole session folder, so what a module keeps there lasts only as long as the session is in use.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand.
