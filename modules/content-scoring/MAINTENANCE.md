# Maintaining content-scoring

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/wiring/shared/test_flags.py` tests the flags and the checks of the options, with a given day as today.
- `__tests__/wiring/shared/test_scoring_wiring.py` wires a temporary profile that loads this module, the fixture module of `__fixtures__/wiring/shared/`, and a brand's agent module, on a temporary engine root with a temporary home, and lists every issue of that wiring.

## Generated files

None.

## Forms that others rely on

The module reads the form `entry_metadata` of `lib/forms/` in the last phase, so a module hands it in an earlier phase. It hands nothing.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. A new field of the metadata that the module judges is written into the README's section *Flags*, under *Forms handed and read*.
