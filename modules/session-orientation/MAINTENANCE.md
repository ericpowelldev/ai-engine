# Maintaining session-orientation

## Tests

Run each `test_*.py` file under `__tests__/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/utils/report/` tests the report's own logic: the part `issues`, the choice and the cut of the parts, the parts file, and the part `entry documents`.
- `__tests__/wiring/shared/` wires a temporary profile that loads a fixture module handing parts and this module, in a temporary engine root and a temporary home, and runs the script `report` through the entry script of that engine root.
- The test of each brand's wiring wires a temporary profile that loads the fixture module, this module, and that brand's agent module, and runs the action at the start of a session as the agent runs it, with a sample of the event's input.

## Generated files

The parts file of the report, `<entry name>/report-parts.json` in the wired folder, written by the shared wiring. Its form belongs to `utils/report/parts_file.py`.

## Forms that others rely on

- The form `orientation_report_part` of the engine's library, which this module reads.
- The variables that a script part finds in its environment: the session's wired folder, brand, and identifier, named by the engine's baseline and library.
- The settings entry that each brand's wiring hands to that brand's settings file.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test.
