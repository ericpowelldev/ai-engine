# Maintaining content-lookup

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

`__tests__/utils/lookup/test_lookup.py` runs the script on the wired folder of a temporary profile that loads this module, the two fixture modules of `__fixtures__/wiring/shared/`, and a brand's agent module, on a temporary engine root with a temporary home. `__tests__/lookup_test_case.py` holds the wiring and the script runner that both files use. `__tests__/wiring/shared/test_lookup_wiring.py` lists every issue of that wiring. It also tests which definitions the connector writes when a later module replaces an item, and when a piece loaded on demand and an entry share a name.

## Generated files

The definitions file of each wired folder, at the path that `utils/lookup/definitions_file.py` names, written in the write phase. The script reads it and nothing else does.

## Forms that others rely on

None is handed or read. The connector reads the contributions of the write phase: the routed content, the procedures, the pieces loaded on demand, and the items that a later module replaced. The script reads only the definitions file.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. A new kind of contribution that holds named items is added to the definitions file, with the items of that kind that a later module replaced, and to `docs/definitions-file.md`.
