# Maintaining content-retro

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

The test in `__tests__/` wires a temporary profile that loads this module and a brand's agent module, on a temporary engine root with a temporary home.

## Generated files

None.

## Forms that others rely on

None is handed or read. The procedure `retro` is an ordinary document of `procedures/`, which the baseline collects.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand.
