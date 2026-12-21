# Maintaining content-lookup

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

`__tests__/wiring/shared/test_lookup.py` wires a temporary profile that loads this module, the two fixture modules of `__fixtures__/wiring/shared/`, and a brand's agent module, on a temporary engine root with a temporary home, lists every issue of that wiring, and runs the script on the wired folder. It also tests which definition is in effect when a piece loaded on demand and an entry share a name.

## Generated files

The definitions file of each wired folder, at the path that `utils/lookup/definitions_file.py` names, written in the write phase. The script reads it and nothing else does.

## Forms that others rely on

None is handed or read. The connector reads the contributions of the write phase (the routed content, the procedures, and the pieces loaded on demand), so the routed content counts as read whenever this module is loaded. The script reads the places file that the baseline writes into each wired folder.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. A new kind of contribution that holds named items is added to the definitions file and to the README's section *The definitions file*, under *Forms handed and read*.
