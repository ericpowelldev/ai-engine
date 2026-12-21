# Maintaining the module

## Tests

Write what the module's `__tests__/` folder holds (the tests sit in the module's own folder structure, and the fixtures in `__fixtures__/` in the same structure), what each test file proves, and that each `test_*.py` file runs alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

## Generated files

List each file of this module that a script or a connector generates, and what generates it. Write "None." when there are none.

## Forms that others rely on

List each form that this module hands or reads and that other modules rely on, with where its shape is described. Write "None is handed or read." when there are none.

## The engine's maintenance

Write which parts of the engine's maintenance apply to this module, such as its audit items in `audit/items.json`, its content validators, and its `engine_version`, and what a change to the module needs beyond them.
