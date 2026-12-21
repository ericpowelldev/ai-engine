# Maintaining session-status-line

## Tests

Run each `test_*.py` file under `__tests__/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/utils/status/` tests the renderer: the built-in groups, the handed groups' commands, fitting the groups to the width, and the parts file.
- `__tests__/wiring/shared/` tests the choice of the groups from the handed parts and the option.
- The test of each brand's wiring wires a temporary profile that loads a fixture module handing a part, this module, and that brand's agent module, in a temporary engine root and a temporary home, and runs the handed status line as the agent runs it, with a sample of the agent's input.

## Generated files

The parts file of the status line, `<entry name>/status-line.json` in the wired folder, written by the shared wiring. Its form belongs to `utils/status/status_parts_file.py`.

## Forms that others rely on

- The form `status_line_part` of the engine's library, which this module reads.
- The variables that a group's command finds in its environment: the session's wired folder, brand, and identifier, named by the engine's baseline and library.
- The settings entry that each brand's wiring hands to that brand's settings file.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test.
