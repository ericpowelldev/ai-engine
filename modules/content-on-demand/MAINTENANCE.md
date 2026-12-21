# Maintaining content-on-demand

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/utils/loading/test_loading.py` tests the loaded log, the guard's check of the pieces file, and the script `prompt-line`.
- `__tests__/wiring/<brand>/test_loading_wiring.py` wires a temporary profile that loads this module, the fixture module of `__fixtures__/wiring/<brand>/`, which hands pieces loaded on demand, and the brand's agent module, on a temporary engine root and a temporary home, and lists the issues of that wiring exactly. It runs the written actions as the agent runs them, through the engine's entry script with a sample of the event's input, and proves the loaded log in the session's folder.

## Generated files

None in the module. A wiring writes `<entry name>/prompt-line.txt` and `<entry name>/pieces.json` into the wired folder. The scripts write `loaded-log.json`, and briefly the lock folder `loaded-log.lock`, in a session's folder of the profile's state folder.

## Forms that others rely on

- **Handed, in the hand phase:** `on_demand_pointers`, which a brand's wiring reads to write the pointer files.
- **Read, in the write phase:** the pieces loaded on demand that the baseline collects, for the pieces file.
- **Brand's handoff:** a brand's wiring hands the actions at its agent's events in the settings handoff of that brand.
- The loaded log's form, `{"loaded": [<names>]}`, which the guard reads.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. Every script of an agent's event exits 0 on any problem, and only the guard's stop of a write exits otherwise. When the form `on_demand_pointers` gains or loses a field, the hand connector builds it with that change.
