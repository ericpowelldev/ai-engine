# Maintaining content-placeholders

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

It runs each content step on single texts, with the fixture module of `__fixtures__/wiring/shared/`, and wires a temporary profile that loads this module, the fixture module, and a brand's agent module, in a temporary engine root and a temporary home.

## Generated files

None.

## Forms that others rely on

- The placeholders `{{INCLUDE}}`, `{{ENV}}`, `{{SCRIPT}}`, and `{{UTIL}}`, and the markers `when` and `amendable`, as any module writes them in its texts. `docs/placeholders.md` and `docs/markers.md` describe each.
- A module's `scripts` in its `module.json`, which a `{{SCRIPT}}` must name.
- A module's `utils/` folder, inside which a `{{UTIL}}` must name a file.
- The reading of fences, headings, and markers belongs to the library's `documents` folder, and the line that starts a script to its `runs` folder.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test.
