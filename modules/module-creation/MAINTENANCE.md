# Maintaining module-creation

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

The test in `__tests__/` wires a temporary profile that loads this module and a brand's agent module, on a temporary engine root with a temporary home.

## Generated files

None.

## Forms that others rely on

None is handed or read. The procedure `create-module` is an ordinary document of `procedures/`. It calls the engine's entry script by its words `create-module` and `wire`, with the arguments each takes, and it describes what the engine's template of a module holds.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. When the word `create-module` changes its arguments, or the template of a module changes what it holds, the procedure changes with it.
