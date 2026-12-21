# Maintaining content-budgets

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/wiring/shared/test_limits.py` tests the checks of the options and the judgment of loads on their own.
- `__tests__/wiring/shared/test_budgets_wiring.py` wires a temporary profile that loads this module, the fixture module of `__fixtures__/wiring/shared/`, and a brand's agent module, on a temporary engine root with a temporary home, and lists every issue of that wiring.
- `__tests__/utils/loads/test_print_loads.py` runs the script on a temporary wired folder.

## Generated files

The loads file of each wired folder, at the path that `utils/loads/loads_file.py` names, written by the connector of the last phase. The script reads it and nothing else does.

## Forms that others rely on

None is handed. The module reads the measured loads that the baseline gives the last phase, so it judges what a brand's wiring states as loads when it writes: each load's content-type and part, and the module that brought its text. The exemption of a procedure relies on a brand's wiring naming a procedure's file by the procedure's name.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. The settings that name other modules' items, such as the procedures to exempt, belong in a profile's settings, never in this module's defaults.
