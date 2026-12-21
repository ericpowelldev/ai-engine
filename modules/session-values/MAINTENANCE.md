# Maintaining session-values

## Tests

Run each `test_*.py` file under `__tests__/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

The test of each brand's wiring wires a temporary profile that loads this module and that brand's agent module, in a temporary engine root and a temporary home, and runs the action at the start of a session through the entry script of a temporary engine root.

## Generated files

None. The values file of each session is written by `set`, through the engine's library, in the session's folder of the state folder, under a lock folder beside it while a write runs, so that a session and its workers writing at once lose no value.

## Forms that others rely on

- The variable `ENGINE_SESSION_ID`, set at the start of a session, and the session's folder in the state folder. The variable's name and the reading and writing of values belong to the library's `sessions` folder, which other modules use directly.
- The settings entry that each brand's wiring hands to that brand's settings file.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test.
