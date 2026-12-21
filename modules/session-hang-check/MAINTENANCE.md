# Maintaining session-hang-check

## Tests

Run each `test_*.py` file under `__tests__/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- The test under `__tests__/utils/` runs the neutral watcher in the test's process with a fake clock, over fixture transcripts that a small fixture reader of the neutral model reads.
- The test of each brand's wiring wires a temporary profile that loads this module and that brand's agent module, on a temporary engine root and a temporary home, runs a hook's command as the agent runs it through the entry script, with waits short enough to wake within a second, and checks how the brand's event input becomes the neutral event.

## Generated files

The wiring writes `<entry name>/hang-check.json` into the wired folder: the waits, the state folder, and the path of the transcript reader, which the watcher reads. The watcher writes its state in the session's folder of the state folder.

## Forms that others rely on

- It reads the place of a transcript reader (`lib/forms/transcript_reader.py`) handed for the brand, and the command of the brand's wake adapter, under the handoff that the brand's own wiring documents name. Without either, the wiring reports an issue and wires no hang check.
- It hands its hook entries to the brand's settings file, under the handoff that the brand's own wiring documents name.
- It reads a worker's transcript through the reader's `worker_transcript` and `read_increment`, and tells a call that starts a worker from the neutral model's worker launches.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. The watcher reads a transcript only through the neutral model of the library's `transcripts` folder.
