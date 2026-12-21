# Maintaining content-placeholders

## Tests

Run the test file under `__tests__/wiring/shared/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

It runs each content step on single texts, with the fixture module of `__fixtures__/wiring/shared/`, and wires a temporary profile that loads this module, the fixture module, and the agent module of one brand, in a temporary engine root and a temporary home.

## Generated files

None.

## Forms that others rely on

- The placeholders `{{INCLUDE}}`, `{{ENV}}`, and `{{SCRIPT}}`, and the markers `when` and `amendable`, as any module writes them in its texts.
- A module's `scripts` in its `module.json`, which a `{{SCRIPT}}` must name.
- The reading of fences, headings, and markers belongs to the library's `documents` folder, and the line that starts a script to its `runs` folder.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test.
