# Maintaining engine-update

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

The test of the script works on git repositories in a temporary folder only: a bare origin, a working repository that publishes versions to it, and a clone that stands for the engine, with a temporary home and an empty git configuration. No test reaches a real remote or the engine's own folder.

## Generated files

None.

## Forms that others rely on

None is handed or read. The script relies on the engine's version file and on the form of a stable version tag.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. A change to the form of the engine's version, or to how its releases are tagged, changes this script too.
