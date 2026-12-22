# Maintaining session-wrap

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

- The tests under `__tests__/utils/` run the scripts and the neutral watcher in the test's process, the watcher with a fake clock over fixture transcripts that a small fixture reader of the neutral model reads.
- The test of each brand's wiring wires a temporary profile that loads this module and that brand's agent module, on a temporary engine root and a temporary home, runs the command of the agent's action at an event as the agent runs it through the entry script, with waits short enough to wake within a second, and runs the scripts through the entry script.

## Generated files

The wiring writes `<module key>/cold-wrap.json` into the wired folder: the waits, the state folder, and the path of the transcript reader, which the watcher reads. The watcher writes its state, and the script `notes` writes `notes.md`, in the session's folder of the state folder.

## Forms that others rely on

- It reads the place of a transcript reader (`lib/forms/transcript_reader.py`) handed for the brand, and the command of the brand's wake adapter, under the handoff that the brand's own wiring documents name. Without either, the wiring reports an issue and wires no cold wrap.
- It hands a piece of the always-on text (`lib/forms/always_on_text.py`).
- It hands its entry for the agent's event to the brand's settings file, under the handoff that the brand's own wiring documents name.
- The procedure `wrap` has the amendable parts `Records` and `Report`, and the procedure `cold-wrap` has the amendable part `Records`, which another module may amend.
- It reads the session's identifier variable and the session's values through the library's `sessions` folder.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. The watcher reads a transcript only through the neutral model of the library's `transcripts` folder.
