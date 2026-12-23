# Maintaining the module

## Tests

Write what the module's `__tests__/` folder holds (the tests sit in the module's own folder structure, and the fixtures in `__fixtures__/` in the same structure), what each test file proves, and the line: Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

## Generated files

List each file of this module that a script or a connector generates, and what generates it. Write "None." when there are none.

## Forms that others rely on

List each form that this module hands or reads and that other modules rely on, with where its shape is described. Write "None is handed or read." when there are none.

## The engine's maintenance

Start with this line: The engine's rules for module code, tests, and texts apply as they stand.

Then write which parts of the engine's maintenance apply to this module, such as its audit items in `audit/items.json` (with `audit/planted.json` and `audit/exceptions.json` beside it where it has them), its content validators, and its `engine_version`, and what a change to the module needs beyond them.
