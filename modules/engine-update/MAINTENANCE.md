# Maintaining engine-update

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

The test of the script works on git repositories in a temporary folder only: a bare origin, a working repository that publishes versions to it, and a clone that stands for the engine, with a temporary home and an empty git configuration. No test reaches a real remote or the engine's own folder. The test in `__tests__/` wires a temporary profile that loads this module and a brand's agent module.

## Generated files

None.

## Forms that others rely on

None is handed or read. The script relies on the engine's version file and on the form of a stable version tag.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. A change to the form of the engine's version, or to how its releases are tagged, changes this script too.
